"""Auto-apply Viral Reel Master Style Sheet to new reels using Edge-TTS, Whisper, Hyperframes, and FFmpeg."""

import argparse
import asyncio
import html
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STYLE_JSON = ROOT / "style-sheet" / "master-style-sheet.json"
STYLE_CSS = ROOT / "style-sheet" / "master-style.css"


def load_style() -> dict:
    return json.loads(STYLE_JSON.read_text(encoding="utf-8"))


async def generate_tts(text: str, out_mp3: Path, voice: str, rate: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    await communicate.save(str(out_mp3))


def extract_audio(video_path: Path, out_wav: Path) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(video_path), "-vn", "-ac", "1", "-ar", "16000", str(out_wav)],
        check=True,
    )


def transcribe_chunks(audio_path: Path, model_name: str, max_words: int) -> tuple[list[dict], float]:
    import whisper

    model = whisper.load_model(model_name)
    result = model.transcribe(str(audio_path), word_timestamps=True)
    words = []
    for seg in result.get("segments", []):
        for w in seg.get("words", []):
            txt = w["word"].strip()
            if txt:
                words.append({"word": txt, "start": float(w["start"]), "end": float(w["end"])})

    chunks = []
    for i in range(0, len(words), max_words):
        group = words[i : i + max_words]
        if not group:
            continue
        # Highlight the longest word in each chunk as power keyword
        hl_idx = max(range(len(group)), key=lambda idx: len(group[idx]["word"]))
        chunks.append(
            {
                "start": group[0]["start"],
                "end": group[-1]["end"],
                "words": [g["word"] for g in group],
                "highlightIndex": hl_idx,
            }
        )

    duration = max((c["end"] for c in chunks), default=5.0) + 0.5
    return chunks, duration


def build_html(
    out_dir: Path,
    style: dict,
    badge: str,
    handle: str,
    caption_mode: str,
    chunks: list[dict],
    duration: float,
    media_rel: str | None,
    audio_rel: str,
) -> Path:
    shutil.copy2(STYLE_CSS, out_dir / "master-style.css")
    fps = style["canvas"]["fps"]
    chunks_json = json.dumps(chunks, ensure_ascii=False)

    bg_media = (
        f'<video src="{html.escape(media_rel)}" autoplay muted playsinline style="width:100%;height:100%;object-fit:cover;"></video>'
        if media_rel
        else '<div style="width:100%;height:100%;display:flex;align-items:center;justify-content:center;opacity:0.25;font-size:42px;">STAGE MEDIA</div>'
    )

    caption_container = (
        '<div class="vr-lower-third"><div class="vr-progress-track"><div id="prog" class="vr-progress-fill"></div></div><div id="cap" class="vr-lower-third-text"></div></div>'
        if caption_mode == "lowerThirdProgress"
        else '<div class="vr-caption-zone"><div id="cap"></div></div>'
    )

    doc = f"""<!doctype html>
<html lang="hi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=1080, initial-scale=1" />
  <link rel="stylesheet" href="./master-style.css" />
</head>
<body>
  <div id="composition" class="vr-reel-canvas" data-duration="{duration:.2f}" data-fps="{fps}">
    <audio src="{html.escape(audio_rel)}" data-start="0"></audio>
    <div class="vr-top-pill-wrap"><div class="vr-top-pill vr-anim-pop">{html.escape(badge)}</div></div>
    <div class="vr-stage">{bg_media}</div>
    {caption_container}
    <div class="vr-watermark"><div class="vr-watermark-pill">{html.escape(handle)}</div></div>
  </div>
  <script>
    const CHUNKS = {chunks_json};
    const MODE = {json.dumps(caption_mode)};
    const DURATION = {duration:.2f};
    const capEl = document.getElementById('cap');
    const progEl = document.getElementById('prog');

    function renderAt(t) {{
      if (progEl) progEl.style.width = Math.min(100, (t / DURATION) * 100) + '%';
      const active = CHUNKS.find(c => t >= c.start && t <= c.end);
      if (!active) {{ capEl.innerHTML = ''; capEl.className = ''; return; }}
      const cls = MODE === 'cardHighlight' ? 'vr-caption-card' : (MODE === 'lowerThirdProgress' ? 'vr-lower-third-text' : 'vr-caption-stroke');
      capEl.className = cls + ' vr-anim-pop';
      capEl.innerHTML = active.words.map((w, i) => i === active.highlightIndex ? `<span class="hl">${{w}}</span>` : w).join(' ');
    }}

    window.__hyperframesTick = renderAt;
    renderAt(0);
  </script>
</body>
</html>
"""
    html_path = out_dir / "index.html"
    html_path.write_text(doc, encoding="utf-8")
    return html_path


def normalize_master(input_mp4: Path, output_mp4: Path, target_lufs: float, true_peak: float) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(input_mp4),
            "-c:v", "copy",
            "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=4",
            "-ar", "44100", "-ac", "2",
            str(output_mp4),
        ],
        check=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Auto-apply Viral Reel Master Style Sheet to a new reel.")
    parser.add_argument("--name", required=True, help="Output reel slug (e.g. reel-04)")
    parser.add_argument("--script", help="Voiceover script text (uses Edge-TTS)")
    parser.add_argument("--video", help="Path to raw footage MP4")
    parser.add_argument("--badge", default="दिमागी पहेली", help="Top pill badge text")
    parser.add_argument("--handle", default="@viral.studio", help="Watermark handle")
    parser.add_argument("--mode", choices=["strokePop", "cardHighlight", "lowerThirdProgress"], help="Caption style mode")
    parser.add_argument("--voice", help="Edge-TTS voice override")
    args = parser.parse_args()

    if not args.script and not args.video:
        parser.error("Provide at least --script or --video")

    style = load_style()
    work_dir = ROOT / "compositions" / args.name
    work_dir.mkdir(parents=True, exist_ok=True)
    export_dir = ROOT / "export"
    export_dir.mkdir(parents=True, exist_ok=True)

    audio_file = work_dir / "audio.mp3"
    media_rel = None
    if args.video:
        src_vid = Path(args.video).resolve()
        dst_vid = work_dir / src_vid.name
        shutil.copy2(src_vid, dst_vid)
        media_rel = f"./{src_vid.name}"
        if not args.script:
            audio_file = work_dir / "audio.wav"
            extract_audio(dst_vid, audio_file)

    if args.script:
        vo_cfg = style["soundDesign"]["voiceover"]
        asyncio.run(generate_tts(args.script, audio_file, args.voice or vo_cfg["recommendedVoices"][0], vo_cfg["rate"]))

    w_cfg = style["whisper"]
    chunks, duration = transcribe_chunks(audio_file, w_cfg["model"], w_cfg["maxWordsPerSubtitle"])
    mode = args.mode or style["typography"]["defaultCaptionMode"]
    build_html(work_dir, style, args.badge, args.handle, mode, chunks, duration, media_rel, f"./{audio_file.name}")

    raw_render = work_dir / "raw_render.mp4"
    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"
    subprocess.run([npx_cmd, "hyperframes", "render", str(work_dir), "-o", str(raw_render)], check=True)

    final_out = export_dir / f"{args.name}.mp4"
    m_cfg = style["soundDesign"]["master"]
    normalize_master(raw_render, final_out, m_cfg["targetLufs"], m_cfg["truePeakMaxDb"])
    print(f"Exported styled reel: {final_out}")


if __name__ == "__main__":
    main()
