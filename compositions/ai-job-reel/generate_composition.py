import html
import json
from pathlib import Path
import shutil

DIR = Path(__file__).resolve().parent
ROOT = DIR.parent.parent
STYLE_CSS = ROOT / "style-sheet" / "master-style.css"


def align_clean_chunks(beats: list[dict], whisper_chunks: list[dict]) -> list[dict]:
    """Map clean Devanagari script words onto Whisper-timed intervals per beat."""
    clean_chunks = []
    for b in beats:
        b_start, b_end = b["start"], b["end"]
        words = [w for w in b["text"].replace("...", " ").split() if w]
        # Find whisper chunks overlapping this beat
        w_in_beat = [c for c in whisper_chunks if c["end"] > b_start and c["start"] < b_end]
        total_span = max(0.5, b_end - b_start)
        if not w_in_beat:
            step = total_span / max(1, (len(words) + 3) // 4)
            for idx, i in enumerate(range(0, len(words), 4)):
                grp = words[i : i + 4]
                hl = max(range(len(grp)), key=lambda j: len(grp[j]))
                clean_chunks.append({
                    "start": round(b_start + idx * step, 3),
                    "end": round(min(b_end, b_start + (idx + 1) * step), 3),
                    "words": grp,
                    "highlightIndex": hl,
                })
            continue

        # Group clean words into roughly same number of chunks as whisper chunks in this beat
        n_groups = max(1, min(len(w_in_beat), (len(words) + 2) // 3))
        chunk_size = max(2, round(len(words) / n_groups))
        groups = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]
        for idx, grp in enumerate(groups):
            t0 = b_start + (idx / len(groups)) * total_span
            t1 = b_start + ((idx + 1) / len(groups)) * total_span
            # Snap to nearest whisper boundary when available
            if idx < len(w_in_beat):
                t0 = max(b_start, w_in_beat[idx]["start"]) if idx > 0 else b_start
            if idx + 1 < len(w_in_beat):
                t1 = min(b_end, w_in_beat[idx + 1]["start"])
            else:
                t1 = b_end
            if t1 <= t0:
                t1 = min(b_end, t0 + 0.8)
            hl = max(range(len(grp)), key=lambda j: len(grp[j].strip("।,!?.")))
            clean_chunks.append({
                "start": round(t0, 3),
                "end": round(t1, 3),
                "words": grp,
                "highlightIndex": hl,
            })
    return clean_chunks


def main():
    shutil.copy2(STYLE_CSS, DIR / "master-style.css")
    meta = json.loads((DIR / "timeline.json").read_text(encoding="utf-8"))
    duration = meta["duration"]
    beats = meta["beats"]
    chunks = align_clean_chunks(beats, meta["chunks"])

    # Compute exact beat display windows (bridge the 0.28s pause cleanly)
    windows = []
    for i, b in enumerate(beats):
        st = b["start"]
        en = beats[i + 1]["start"] if i + 1 < len(beats) else duration
        windows.append((st, round(en - st, 3)))

    caption_clips = []
    for idx, c in enumerate(chunks):
        dur = max(0.35, round(c["end"] - c["start"], 3))
        spans = " ".join(
            f'<span class="hl">{html.escape(w)}</span>' if i == c["highlightIndex"] else html.escape(w)
            for i, w in enumerate(c["words"])
        )
        caption_clips.append(
            f'      <div id="cap-{idx}" class="clip vr-caption-stroke vr-anim-pop" data-start="{c["start"]}" data-duration="{dur}" style="display:flex;align-items:center;justify-content:center;gap:14px;flex-wrap:wrap;">{spans}</div>'
        )
    captions_html = "\n".join(caption_clips)

    doc = f"""<!doctype html>
<html lang="hi">
<head>
  <meta charset="utf-8" />
  <title>AI आपकी नौकरी छीन लेगा?</title>
  <link rel="stylesheet" href="./master-style.css" />
  <script src="https://cdn.jsdelivr.net/npm/gsap@3/dist/gsap.min.js"></script>
  <style>
    .scene-card {{
      position: absolute; inset: 0; display: flex; flex-direction: column;
      align-items: center; justify-content: center; gap: 28px; padding: 0 54px;
    }}
    .pill-tag {{
      background: rgba(255,255,255,0.12); border: 2px solid rgba(255,255,255,0.22);
      padding: 12px 30px; border-radius: 999px; font-size: 34px; font-weight: 700; color: #fff;
    }}
    .pill-tag.gold {{ background: #F7C531; color: #1A1D2E; border-color: #F7C531; }}
    .pill-tag.red {{ background: #E63946; color: #fff; border-color: #E63946; }}
    .pill-tag.teal {{ background: #2EC4B6; color: #0D1126; border-color: #2EC4B6; }}
    .grid-2x2 {{
      display: grid; grid-template-columns: 1fr 1fr; gap: 24px; width: 100%; max-width: 860px;
    }}
    .skill-box {{
      background: rgba(255,255,255,0.08); border: 2px solid rgba(247,197,49,0.45);
      border-radius: 24px; padding: 30px 20px; text-align: center;
      font-size: 36px; font-weight: 800; color: #fff;
      box-shadow: 0 12px 28px rgba(0,0,0,0.35);
    }}
    .vs-row {{ display: flex; gap: 28px; width: 100%; max-width: 920px; }}
    .vs-col {{
      flex: 1; border-radius: 28px; padding: 34px 24px; text-align: center;
      display: flex; flex-direction: column; align-items: center; gap: 18px;
    }}
    .vs-slow {{ background: rgba(230,57,70,0.16); border: 2px solid #E63946; }}
    .vs-fast {{ background: rgba(46,196,182,0.18); border: 2px solid #2EC4B6; }}
    .cta-box {{
      background: #FFFFFF; color: #1A1D2E; border-radius: 30px; padding: 42px 48px;
      text-align: center; width: 860px; box-shadow: 0 24px 60px rgba(0,0,0,0.55);
      display: flex; flex-direction: column; align-items: center; gap: 24px;
    }}
    .share-btn {{
      background: #2563EB; color: #fff; font-size: 38px; font-weight: 800;
      padding: 18px 64px; border-radius: 18px;
    }}
  </style>
</head>
<body>
  <div id="root" class="vr-reel-canvas" data-composition-id="root" data-width="1080" data-height="1920" data-duration="{duration:.2f}" data-fps="30">
    <audio id="main-audio" src="./master_audio.wav" data-start="0"></audio>

    <!-- Animated Top Progress Bar (Ref 03 style) -->
    <div class="vr-progress-track" style="z-index:40;">
      <div id="prog-fill" class="vr-progress-fill" style="width:100%;transform-origin:left center;"></div>
    </div>

    <!-- Zone 1: Top Topic Pill -->
    <div class="vr-top-pill-wrap">
      <div class="vr-top-pill">🤖 AI vs इंसान</div>
    </div>

    <!-- Zone 2: Center Storytelling Stage -->
    <div class="vr-stage">

      <!-- Scene 0: Hook (0 - 8.73s) -->
      <div id="scene-0" class="clip scene-card" data-start="{windows[0][0]}" data-duration="{windows[0][1]}">
        <svg width="420" height="420" viewBox="0 0 240 240">
          <circle cx="120" cy="120" r="102" fill="rgba(247,197,49,0.12)" stroke="#F7C531" stroke-width="3" stroke-dasharray="10 8"/>
          <rect x="65" y="65" width="110" height="100" rx="24" fill="#1E293B" stroke="#2EC4B6" stroke-width="5"/>
          <circle cx="96" cy="108" r="11" fill="#F7C531"/>
          <circle cx="144" cy="108" r="11" fill="#F7C531"/>
          <rect x="92" y="135" width="56" height="10" rx="5" fill="#2EC4B6"/>
          <line x1="120" y1="40" x2="120" y2="65" stroke="#2EC4B6" stroke-width="5"/>
          <circle cx="120" cy="34" r="9" fill="#E63946"/>
        </svg>
        <div class="pill-tag red">क्या AI आपकी नौकरी छीन लेगा?</div>
        <div class="pill-tag">🤔 आधी बात जानते हैं!</div>
      </div>

      <!-- Scene 1: Curiosity (8.73 - 20.89s) -->
      <div id="scene-1" class="clip scene-card" data-start="{windows[1][0]}" data-duration="{windows[1][1]}">
        <div class="pill-tag gold">⚡ कुछ ही सेकंड में!</div>
        <div class="grid-2x2">
          <div class="skill-box">💻 कोडिंग</div>
          <div class="skill-box">🎨 डिजाइनिंग</div>
          <div class="skill-box">🎬 वीडियो एडिटिंग</div>
          <div class="skill-box">✍️ कंटेंट राइटिंग</div>
        </div>
        <div class="pill-tag">⏱️ घंटों का काम → सेकंडों में</div>
      </div>

      <!-- Scene 2: Reality Check (20.89 - 33.74s) -->
      <div id="scene-2" class="clip scene-card" data-start="{windows[2][0]}" data-duration="{windows[2][1]}">
        <svg width="320" height="320" viewBox="0 0 200 200">
          <path d="M100 18 L170 46 V104 C170 148 138 178 100 188 C62 178 30 148 30 104 V46 Z" fill="#1E293B" stroke="#2EC4B6" stroke-width="6"/>
          <path d="M72 104 L92 124 L132 80" fill="none" stroke="#F7C531" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>
        <div class="pill-tag teal">AI सबकी नौकरी नहीं छीनेगा</div>
        <div class="pill-tag red">⚠️ खतरा: सीखना बंद करना</div>
      </div>

      <!-- Scene 3: Comparison (33.74 - 48.23s) -->
      <div id="scene-3" class="clip scene-card" data-start="{windows[3][0]}" data-duration="{windows[3][1]}">
        <div class="pill-tag gold">एक ही कंपनी • दो लोग</div>
        <div class="vs-row">
          <div class="vs-col vs-slow">
            <div style="font-size:74px;">😓</div>
            <div style="font-size:36px;font-weight:800;">बिना AI</div>
            <div class="pill-tag red">⏳ 8 घंटे</div>
          </div>
          <div class="vs-col vs-fast">
            <div style="font-size:74px;">🚀</div>
            <div style="font-size:36px;font-weight:800;">AI के साथ</div>
            <div class="pill-tag teal">⚡ 2 घंटे</div>
          </div>
        </div>
        <div class="pill-tag">कंपनी किसे पसंद करेगी?</div>
      </div>

      <!-- Scene 4: Impact (48.23 - 58.57s) -->
      <div id="scene-4" class="clip scene-card" data-start="{windows[4][0]}" data-duration="{windows[4][1]}">
        <div style="font-size:110px;">🛡️⚡</div>
        <div class="pill-tag gold">AI को अपना हथियार बनाइए!</div>
        <div style="display:flex;gap:18px;flex-wrap:wrap;justify-content:center;">
          <div class="pill-tag">📚 सीखिए</div>
          <div class="pill-tag">🧪 प्रयोग कीजिए</div>
          <div class="pill-tag teal">📈 अपग्रेड कीजिए</div>
        </div>
      </div>

      <!-- Scene 5: CTA (58.57 - 71.19s) -->
      <div id="scene-5" class="clip scene-card" data-start="{windows[5][0]}" data-duration="{windows[5][1]}" style="background:rgba(10,14,30,0.72);">
        <div class="cta-box">
          <div style="font-size:44px;font-weight:800;">भविष्य उनका है जो <span style="color:#E63946;">AI</span> चलाना जानते हैं!</div>
          <div class="share-btn">📤 दोस्त को शेयर करो</div>
          <div style="font-size:30px;font-weight:700;color:#475569;">@ उस दोस्त को टैग करें 👇</div>
        </div>
      </div>

    </div>

    <!-- Zone 3: Word-Synced Captions -->
    <div class="vr-caption-zone">
{captions_html}
    </div>

    <!-- Zone 4: Watermark -->
    <div class="vr-watermark">
      <div class="vr-watermark-pill">@viral.studio</div>
    </div>
  </div>

  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#prog-fill", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {duration:.2f}, ease: "none" }}, 0);
    const beatStarts = {[b["start"] for b in beats]};
    beatStarts.forEach((st, idx) => {{
      tl.fromTo(`#scene-${{idx}}`, {{ opacity: 0, scale: 0.94 }}, {{ opacity: 1, scale: 1, duration: 0.167, ease: "power3.out" }}, st);
    }});
    window.__timelines = window.__timelines || {{}};
    window.__timelines["root"] = tl;
  </script>
</body>
</html>
"""
    (DIR / "index.html").write_text(doc, encoding="utf-8")
    print(f"Generated index.html with {len(chunks)} synced captions and 6 animated scenes.")


if __name__ == "__main__":
    main()
