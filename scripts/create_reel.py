"""Customizable Viral Reel Generator (Edge-TTS + Whisper + Hyperframes + FFmpeg).

Supports full parameter customization via CLI flags, JSON presets, or auto-parsed idea.txt scripts.
"""

import argparse
import asyncio
import html
import json
import math
import os
import re
import shutil
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
STYLE_JSON = ROOT / "style-sheet" / "master-style-sheet.json"
STYLE_CSS = ROOT / "style-sheet" / "master-style.css"

THEMES = {
    "midnight": {
        "bg": "linear-gradient(180deg, #0D1126 0%, #1B1F3B 65%, #16192E 100%)",
        "accent": "#F7C531",
        "secondary": "#2EC4B6",
        "danger": "#E63946",
    },
    "spotlight": {
        "bg": "radial-gradient(circle at 50% 38%, #262B4D 0%, #111428 65%, #090B16 100%)",
        "accent": "#F7C531",
        "secondary": "#38BDF8",
        "danger": "#E63946",
    },
    "crimson": {
        "bg": "linear-gradient(180deg, #1E0B14 0%, #2D1120 60%, #12080E 100%)",
        "accent": "#F7C531",
        "secondary": "#FB7185",
        "danger": "#FF4D6D",
    },
    "emerald": {
        "bg": "linear-gradient(180deg, #071E22 0%, #0F2E33 60%, #071417 100%)",
        "accent": "#2EC4B6",
        "secondary": "#F7C531",
        "danger": "#FF6B6B",
    },
    "daylight": {
        "bg": "linear-gradient(180deg, #1E3A5F 0%, #2B4C7E 55%, #16243B 100%)",
        "accent": "#F7C531",
        "secondary": "#38BDF8",
        "danger": "#F97316",
    },
}

SCENE_ICONS = ["🧠", "⏳", "🧩", "⚖️", "⚡", "📤"]


def parse_idea_file(path: Path) -> tuple[str, list[dict]]:
    """Auto-parse title and scene beats from a markdown/text idea file."""
    lines = path.read_text(encoding="utf-8").splitlines()
    title = "दिमागी सच"
    beats = []
    cur_key = None
    cur_label = None
    cur_texts = []

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#") or "Title:" in line:
            clean = re.sub(r"^[#*🎬\s]+", "", line).replace("Title:", "").strip("* ")
            if clean:
                title = clean[:28]
            continue
        # Match scene/section headers like **Scene 1 – HOOK (0–5 sec)** or **[0–5 Sec | Powerful Hook]**
        if (line.startswith("**") and line.endswith("**")) or (line.startswith("[") and line.endswith("]")):
            if cur_texts:
                beats.append({
                    "key": cur_key or f"beat_{len(beats)}",
                    "label": cur_label or f"Beat {len(beats) + 1}",
                    "text": " ".join(cur_texts),
                })
                cur_texts = []
            header = line.strip("*[] ")
            cur_label = header
            cur_key = re.sub(r"[^a-z0-9]+", "_", header.lower()).strip("_")[:20] or f"beat_{len(beats)}"
            continue
        # Spoken line (strip surrounding quotes)
        spoken = line.strip('""\'“”')
        if spoken:
            cur_texts.append(spoken)

    if cur_texts:
        beats.append({
            "key": cur_key or f"beat_{len(beats)}",
            "label": cur_label or f"Beat {len(beats) + 1}",
            "text": " ".join(cur_texts),
        })
    return title, beats


async def gen_tts_beats(beats: list[dict], out_dir: Path, voice: str, rate: str, pitch: str):
    import edge_tts

    for idx, b in enumerate(beats):
        mp3 = out_dir / f"beat_{idx}.mp3"
        comm = edge_tts.Communicate(b["text"], voice=voice, rate=rate, pitch=pitch)
        await comm.save(str(mp3))


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def synth_bgm_and_sfx(beat_starts: list[float], total_dur: float, out_wav: Path, bgm_style: str):
    sr = 44100
    n = int(total_dur * sr)
    t = np.linspace(0, total_dur, n, endpoint=False)

    if bgm_style == "none":
        bgm = np.zeros(n, dtype=np.float64)
    elif bgm_style == "upbeat":
        bgm = (
            0.03 * np.sin(2 * math.pi * 130.81 * t)
            + 0.025 * np.sin(2 * math.pi * 196.0 * t)
            + 0.02 * np.exp(-((t % 0.25) * 35.0)) * np.sin(2 * math.pi * 659.25 * t)
        )
    elif bgm_style == "minimal":
        bgm = 0.03 * np.sin(2 * math.pi * 98.0 * t) + 0.015 * np.sin(2 * math.pi * 146.83 * t)
    else:  # mystery
        bgm = (
            0.035 * np.sin(2 * math.pi * 110.0 * t)
            + 0.025 * np.sin(2 * math.pi * 164.81 * t)
            + 0.015 * np.sin(2 * math.pi * 220.0 * t) * (0.6 + 0.4 * np.sin(2 * math.pi * 0.5 * t))
            + 0.02 * np.exp(-((t % 0.5) * 45.0)) * np.sin(2 * math.pi * 880.0 * t)
        )

    sfx = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(42)

    def add_whoosh(center_t: float):
        dur = 0.22
        i0 = max(0, int((center_t - dur / 2) * sr))
        i1 = min(n, i0 + int(dur * sr))
        if i1 <= i0:
            return
        lt = np.linspace(0, 1, i1 - i0)
        env = np.sin(math.pi * lt) ** 1.5
        noise = rng.normal(0, 1, i1 - i0)
        sweep = np.sin(2 * math.pi * (220 + 600 * lt) * lt * dur)
        sfx[i0:i1] += 0.18 * env * (0.6 * noise + 0.4 * sweep)

    def add_ding(start_t: float, freq: float = 1046.5):
        dur = 0.42
        i0 = max(0, int(start_t * sr))
        i1 = min(n, i0 + int(dur * sr))
        if i1 <= i0:
            return
        lt = np.linspace(0, dur, i1 - i0)
        env = np.exp(-lt * 8.5)
        sfx[i0:i1] += 0.22 * env * (np.sin(2 * math.pi * freq * lt) + 0.4 * np.sin(2 * math.pi * freq * 1.5 * lt))

    add_ding(0.05, 880.0)
    for bt in beat_starts[1:]:
        add_whoosh(bt)
        add_ding(bt + 0.04, 1174.66)

    mix = np.clip(bgm + sfx, -0.95, 0.95)
    pcm = (mix * 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def align_clean_chunks(beats: list[dict], whisper_words: list[dict], max_words: int) -> list[dict]:
    clean_chunks = []
    for b in beats:
        b_start, b_end = b["start"], b["end"]
        words = [w for w in b["text"].replace("...", " ").split() if w]
        w_in_beat = [w for w in whisper_words if w["end"] > b_start and w["start"] < b_end]
        total_span = max(0.5, b_end - b_start)

        groups = [words[i : i + max_words] for i in range(0, len(words), max_words)]
        for idx, grp in enumerate(groups):
            t0 = b_start + (idx / max(1, len(groups))) * total_span
            t1 = b_start + ((idx + 1) / max(1, len(groups))) * total_span
            if w_in_beat:
                w_idx0 = min(len(w_in_beat) - 1, int((idx / len(groups)) * len(w_in_beat)))
                w_idx1 = min(len(w_in_beat) - 1, int(((idx + 1) / len(groups)) * len(w_in_beat)))
                if idx > 0:
                    t0 = max(b_start, w_in_beat[w_idx0]["start"])
                if idx + 1 < len(groups):
                    t1 = min(b_end, w_in_beat[w_idx1]["start"])
            if t1 <= t0:
                t1 = min(b_end, t0 + 0.6)
            hl = max(range(len(grp)), key=lambda j: len(grp[j].strip("।,!?.")))
            clean_chunks.append({
                "start": round(t0, 3),
                "end": round(t1, 3),
                "words": grp,
                "highlightIndex": hl,
            })
    return clean_chunks


def build_html(cfg: dict, beats: list[dict], chunks: list[dict], duration: float, out_dir: Path):
    shutil.copy2(STYLE_CSS, out_dir / "master-style.css")
    theme = THEMES[cfg["theme"]]
    accent = cfg["accent"] or theme["accent"]
    w, h = map(int, cfg["resolution"].split("x"))
    fps = cfg["fps"]
    trans_sec = round(cfg["transition_ms"] / 1000.0, 3)
    font_scale = cfg["font_scale"]
    mode = cfg["caption_mode"]

    windows = []
    for i, b in enumerate(beats):
        st = b["start"]
        en = beats[i + 1]["start"] if i + 1 < len(beats) else duration
        windows.append((st, round(en - st, 3)))

    scene_blocks = []
    for idx, b in enumerate(beats):
        icon = b.get("icon") or SCENE_ICONS[idx % len(SCENE_ICONS)]
        st, dur = windows[idx]
        is_last = idx == len(beats) - 1
        headline = html.escape(b.get("headline") or b["label"])
        sub = html.escape(b["text"][:95] + ("..." if len(b["text"]) > 95 else ""))
        dim_style = ' style="background:rgba(10,14,30,0.72);"' if is_last else ""
        card_html = (
            f'<div class="cta-box"><div style="font-size:40px;font-weight:800;">{headline}</div>'
            f'<div style="font-size:30px;color:#334155;">{sub}</div>'
            f'<div class="share-btn">📤 शेयर करो</div></div>'
            if is_last
            else f'<div style="font-size:120px;">{icon}</div>'
            f'<div class="pill-tag accent">{headline}</div>'
            f'<div class="pill-tag" style="max-width:860px;text-align:center;">{sub}</div>'
        )
        scene_blocks.append(
            f'      <div id="scene-{idx}" class="clip scene-card" data-start="{st}" data-duration="{dur}"{dim_style}>\n        {card_html}\n      </div>'
        )

    cap_cls = (
        "vr-caption-card" if mode == "cardHighlight"
        else ("vr-lower-third-text" if mode == "lowerThirdProgress" else "vr-caption-stroke")
    )
    cap_blocks = []
    for idx, c in enumerate(chunks):
        dur = max(0.35, round(c["end"] - c["start"], 3))
        spans = " ".join(
            f'<span class="hl">{html.escape(wd)}</span>' if i == c["highlightIndex"] else html.escape(wd)
            for i, wd in enumerate(c["words"])
        )
        cap_blocks.append(
            f'      <div id="cap-{idx}" class="clip {cap_cls} vr-anim-pop" data-start="{c["start"]}" data-duration="{dur}" style="font-size:calc(1em * {font_scale});display:flex;align-items:center;justify-content:center;gap:14px;flex-wrap:wrap;">{spans}</div>'
        )

    prog_html = (
        '<div class="vr-progress-track" style="z-index:40;"><div id="prog-fill" class="vr-progress-fill" style="width:100%;transform-origin:left center;"></div></div>'
        if cfg["show_progress"] else ""
    )
    prog_tween = (
        f'tl.fromTo("#prog-fill", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {duration:.2f}, ease: "none" }}, 0);'
        if cfg["show_progress"] else ""
    )

    cap_wrap_start = '<div class="vr-lower-third">' if mode == "lowerThirdProgress" else '<div class="vr-caption-zone">'

    doc = f"""<!doctype html>
<html lang="hi">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(cfg["badge"])}</title>
  <link rel="stylesheet" href="./master-style.css" />
  <script src="https://cdn.jsdelivr.net/npm/gsap@3/dist/gsap.min.js"></script>
  <style>
    :root {{ --vr-accent-gold: {accent}; }}
    .vr-reel-canvas {{ background: {theme["bg"]}; }}
    .vr-top-pill {{ background: {accent}; }}
    .scene-card {{
      position: absolute; inset: 0; display: flex; flex-direction: column;
      align-items: center; justify-content: center; gap: 26px; padding: 0 54px;
    }}
    .pill-tag {{
      background: rgba(255,255,255,0.12); border: 2px solid rgba(255,255,255,0.22);
      padding: 14px 30px; border-radius: 24px; font-size: 32px; font-weight: 700; color: #fff;
    }}
    .pill-tag.accent {{ background: {accent}; color: #1A1D2E; border-color: {accent}; font-size: 38px; font-weight: 800; }}
    .cta-box {{
      background: #FFFFFF; color: #1A1D2E; border-radius: 30px; padding: 42px 48px;
      text-align: center; width: 860px; box-shadow: 0 24px 60px rgba(0,0,0,0.55);
      display: flex; flex-direction: column; align-items: center; gap: 22px;
    }}
    .share-btn {{
      background: #2563EB; color: #fff; font-size: 36px; font-weight: 800;
      padding: 16px 56px; border-radius: 18px;
    }}
  </style>
</head>
<body>
  <div id="root" class="vr-reel-canvas" data-composition-id="root" data-width="{w}" data-height="{h}" data-duration="{duration:.2f}" data-fps="{fps}">
    <audio id="main-audio" src="./master_audio.wav" data-start="0"></audio>
    {prog_html}
    <div class="vr-top-pill-wrap"><div class="vr-top-pill">{html.escape(cfg["badge"])}</div></div>
    <div class="vr-stage">
{chr(10).join(scene_blocks)}
    </div>
    {cap_wrap_start}
{chr(10).join(cap_blocks)}
    </div>
    <div class="vr-watermark"><div class="vr-watermark-pill">{html.escape(cfg["handle"])}</div></div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {prog_tween}
    const beatStarts = {[b["start"] for b in beats]};
    beatStarts.forEach((st, idx) => {{
      tl.fromTo(`#scene-${{idx}}`, {{ opacity: 0, scale: 0.94 }}, {{ opacity: 1, scale: 1, duration: {trans_sec}, ease: "power3.out" }}, st);
    }});
    window.__timelines = window.__timelines || {{}};
    window.__timelines["root"] = tl;
  </script>
</body>
</html>
"""
    (out_dir / "index.html").write_text(doc, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Customizable Viral Reel Generator")
    parser.add_argument("--name", required=True, help="Output reel slug")
    parser.add_argument("--idea", help="Path to idea.txt / script file")
    parser.add_argument("--preset", help="Path to JSON preset/config file")
    parser.add_argument("--badge", help="Top pill badge text")
    parser.add_argument("--handle", default="@viral.studio", help="Watermark handle")
    parser.add_argument("--theme", choices=list(THEMES.keys()), default="midnight")
    parser.add_argument("--accent", help="Hex accent color override (e.g. #2EC4B6)")
    parser.add_argument("--caption-mode", choices=["strokePop", "cardHighlight", "lowerThirdProgress"], default="strokePop")
    parser.add_argument("--words-per-caption", type=int, default=4)
    parser.add_argument("--font-scale", type=float, default=1.0)
    parser.add_argument("--voice", default="hi-IN-MadhurNeural")
    parser.add_argument("--rate", default="+6%")
    parser.add_argument("--pitch", default="+0Hz")
    parser.add_argument("--pause", type=float, default=0.28, help="Pause between beats (sec)")
    parser.add_argument("--bgm-style", choices=["mystery", "upbeat", "minimal", "none"], default="mystery")
    parser.add_argument("--bgm-volume", type=float, default=0.55)
    parser.add_argument("--lufs", type=float, default=-14.1)
    parser.add_argument("--transition-ms", type=int, default=167)
    parser.add_argument("--resolution", default="1080x1920")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--no-progress", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Build audio, timeline, and index.html without rendering MP4")
    args = parser.parse_args()

    cfg = vars(args)
    cfg["show_progress"] = not args.no_progress
    if args.preset:
        preset_data = json.loads(Path(args.preset).read_text(encoding="utf-8"))
        for k, v in preset_data.items():
            if k in cfg and (cfg[k] == parser.get_default(k) or cfg[k] is None):
                cfg[k] = v

    if not cfg["idea"]:
        parser.error("--idea is required (or specify 'idea' in --preset)")

    parsed_title, beats = parse_idea_file(Path(cfg["idea"]))
    if not cfg["badge"]:
        cfg["badge"] = parsed_title

    out_dir = ROOT / "compositions" / cfg["name"]
    out_dir.mkdir(parents=True, exist_ok=True)
    export_dir = ROOT / "export"
    export_dir.mkdir(parents=True, exist_ok=True)

    asyncio.run(gen_tts_beats(beats, out_dir, cfg["voice"], cfg["rate"], cfg["pitch"]))

    silence_wav = out_dir / "silence.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(cfg["pause"]), str(silence_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    cur = 0.0
    beat_timeline = []
    concat_lines = []
    for idx, b in enumerate(beats):
        wav = out_dir / f"beat_{idx}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(out_dir / f"beat_{idx}.mp3"), "-ar", "44100", "-ac", "1", str(wav)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        d = ffprobe_duration(wav)
        beat_timeline.append({**b, "index": idx, "start": round(cur, 3), "end": round(cur + d, 3)})
        concat_lines.append(f"file '{wav.name}'")
        cur += d
        if idx < len(beats) - 1:
            concat_lines.append(f"file '{silence_wav.name}'")
            cur += cfg["pause"]

    (out_dir / "concat.txt").write_text("\n".join(concat_lines), encoding="utf-8")
    vo_wav = out_dir / "voiceover.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(out_dir / "concat.txt"), "-c", "copy", str(vo_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    total_dur = ffprobe_duration(vo_wav) + 0.6
    bed_wav = out_dir / "bgm_sfx.wav"
    synth_bgm_and_sfx([b["start"] for b in beat_timeline], total_dur, bed_wav, cfg["bgm_style"])

    master_wav = out_dir / "master_audio.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(vo_wav), "-i", str(bed_wav),
            "-filter_complex", f"[0:a]volume=1.0[v];[1:a]volume={cfg['bgm_volume']}[b];[v][b]amix=inputs=2:duration=longest:normalize=0,loudnorm=I={cfg['lufs']}:TP=-0.9:LRA=4[out]",
            "-map", "[out]", "-ar", "44100", "-ac", "2", str(master_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    import whisper
    model = whisper.load_model("small")
    res = model.transcribe(str(vo_wav), language="hi", word_timestamps=True)
    w_words = [
        {"word": w["word"].strip(), "start": float(w["start"]), "end": float(w["end"])}
        for seg in res.get("segments", [])
        for w in seg.get("words", [])
        if w["word"].strip()
    ]
    chunks = align_clean_chunks(beat_timeline, w_words, cfg["words_per_caption"])

    (out_dir / "timeline.json").write_text(
        json.dumps({"config": cfg, "duration": round(total_dur, 3), "beats": beat_timeline, "chunks": chunks}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    build_html(cfg, beat_timeline, chunks, total_dur, out_dir)
    print(f"Prepared composition: {out_dir} ({total_dur:.2f}s, {len(chunks)} captions, theme={cfg['theme']}, mode={cfg['caption_mode']})")

    if args.dry_run:
        return

    raw_mp4 = export_dir / f"{cfg['name']}-raw.mp4"
    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"
    subprocess.run([npx_cmd, "hyperframes", "render", str(out_dir), "-o", str(raw_mp4)], check=True)
    final_mp4 = export_dir / f"{cfg['name']}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_mp4), "-c:v", "copy",
            "-af", f"loudnorm=I={cfg['lufs']}:TP=-0.9:LRA=4", "-ar", "44100", "-ac", "2", str(final_mp4),
        ],
        check=True,
    )
    raw_mp4.unlink(missing_ok=True)
    print(f"Exported: {final_mp4}")


if __name__ == "__main__":
    main()
