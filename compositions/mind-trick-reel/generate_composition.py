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

        n_groups = max(1, min(len(w_in_beat), (len(words) + 2) // 3))
        chunk_size = max(2, round(len(words) / n_groups))
        groups = [words[i : i + chunk_size] for i in range(0, len(words), chunk_size)]
        for idx, grp in enumerate(groups):
            t0 = b_start + (idx / len(groups)) * total_span
            t1 = b_start + ((idx + 1) / len(groups)) * total_span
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
  <title>आपका दिमाग आपको हर दिन धोखा देता है!</title>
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
    .msg-bubble {{
      background: #1E293B; border: 2px solid rgba(255,255,255,0.2); border-radius: 26px;
      padding: 26px 38px; width: 760px; display: flex; align-items: center; justify-content: space-between;
      box-shadow: 0 14px 34px rgba(0,0,0,0.4);
    }}
    .vs-row {{ display: flex; gap: 28px; width: 100%; max-width: 920px; }}
    .vs-col {{
      flex: 1; border-radius: 28px; padding: 34px 24px; text-align: center;
      display: flex; flex-direction: column; align-items: center; gap: 18px;
    }}
    .vs-bad {{ background: rgba(230,57,70,0.16); border: 2px solid #E63946; }}
    .vs-real {{ background: rgba(46,196,182,0.18); border: 2px solid #2EC4B6; }}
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

    <!-- Animated Top Progress Bar -->
    <div class="vr-progress-track" style="z-index:40;">
      <div id="prog-fill" class="vr-progress-fill" style="width:100%;transform-origin:left center;"></div>
    </div>

    <!-- Zone 1: Top Topic Pill -->
    <div class="vr-top-pill-wrap">
      <div class="vr-top-pill">🧠 दिमागी सच</div>
    </div>

    <!-- Zone 2: Center Storytelling Stage -->
    <div class="vr-stage">

      <!-- Scene 0: Hook -->
      <div id="scene-0" class="clip scene-card" data-start="{windows[0][0]}" data-duration="{windows[0][1]}">
        <svg width="390" height="390" viewBox="0 0 240 240">
          <circle cx="120" cy="120" r="102" fill="rgba(230,57,70,0.12)" stroke="#E63946" stroke-width="4" stroke-dasharray="10 8"/>
          <path d="M88 72 C62 72 52 96 58 118 C48 134 58 164 84 166 C92 178 112 178 118 164 L118 76 C110 72 98 72 88 72 Z" fill="#1E293B" stroke="#F7C531" stroke-width="5"/>
          <path d="M152 72 C178 72 188 96 182 118 C192 134 182 164 156 166 C148 178 128 178 122 164 L122 76 C130 72 142 72 152 72 Z" fill="#1E293B" stroke="#2EC4B6" stroke-width="5"/>
          <circle cx="120" cy="40" r="16" fill="#E63946"/>
          <text x="120" y="47" text-anchor="middle" fill="#fff" font-size="22" font-weight="800">!</text>
        </svg>
        <div class="pill-tag red">हर दिन धोखा देने वाली चीज़?</div>
        <div class="pill-tag gold">🧠 आपका अपना दिमाग!</div>
      </div>

      <!-- Scene 1: Curiosity -->
      <div id="scene-1" class="clip scene-card" data-start="{windows[1][0]}" data-duration="{windows[1][1]}">
        <svg width="340" height="340" viewBox="0 0 220 220">
          <circle cx="110" cy="110" r="88" fill="#1E293B" stroke="#F7C531" stroke-width="5"/>
          <line x1="110" y1="110" x2="110" y2="56" stroke="#F7C531" stroke-width="7" stroke-linecap="round"/>
          <line x1="110" y1="110" x2="148" y2="128" stroke="#E63946" stroke-width="6" stroke-linecap="round"/>
          <circle cx="110" cy="110" r="7" fill="#fff"/>
          <path d="M168 38 A22 22 0 1 0 192 62 A16 16 0 1 1 168 38 Z" fill="#F7C531"/>
        </svg>
        <div class="pill-tag gold">🌙 पूरी रात... 02:00 AM</div>
        <div class="pill-tag">💭 एक ही बात बार-बार सोचना</div>
      </div>

      <!-- Scene 2: Reality Check -->
      <div id="scene-2" class="clip scene-card" data-start="{windows[2][0]}" data-duration="{windows[2][1]}">
        <div style="display:flex;gap:20px;align-items:center;">
          <div class="pill-tag red">🧩 अधूरी जानकारी</div>
          <div style="font-size:48px;font-weight:800;color:#F7C531;">➔</div>
          <div class="pill-tag gold">📖 मनगढ़ंत कहानी</div>
        </div>
        <svg width="260" height="260" viewBox="0 0 200 200">
          <rect x="30" y="30" width="64" height="64" rx="12" fill="#2EC4B6"/>
          <rect x="106" y="30" width="64" height="64" rx="12" fill="#F7C531"/>
          <rect x="30" y="106" width="64" height="64" rx="12" fill="#F7C531"/>
          <rect x="106" y="106" width="64" height="64" rx="12" fill="none" stroke="#E63946" stroke-width="5" stroke-dasharray="8 6"/>
          <text x="138" y="148" text-anchor="middle" fill="#E63946" font-size="34" font-weight="800">?</text>
        </svg>
        <div class="pill-tag teal">और हम उसे सच मान लेते हैं!</div>
      </div>

      <!-- Scene 3: Comparison -->
      <div id="scene-3" class="clip scene-card" data-start="{windows[3][0]}" data-duration="{windows[3][1]}">
        <div class="msg-bubble">
          <div style="font-size:36px;font-weight:700;">💬 मैसेज देखा गया</div>
          <div style="font-size:32px;font-weight:800;color:#38BDF8;">✓✓ Seen • No Reply</div>
        </div>
        <div class="vs-row">
          <div class="vs-col vs-bad">
            <div style="font-size:70px;">😠</div>
            <div style="font-size:34px;font-weight:800;">दिमाग की कहानी</div>
            <div class="pill-tag red">शायद नाराज़ है!</div>
          </div>
          <div class="vs-col vs-real">
            <div style="font-size:70px;">💼</div>
            <div style="font-size:34px;font-weight:800;">असल सच्चाई</div>
            <div class="pill-tag teal">शायद Busy हो!</div>
          </div>
        </div>
      </div>

      <!-- Scene 4: Impact -->
      <div id="scene-4" class="clip scene-card" data-start="{windows[4][0]}" data-duration="{windows[4][1]}">
        <div style="font-size:112px;">🔍💡</div>
        <div class="pill-tag gold">हर सोच सच नहीं होती!</div>
        <div class="pill-tag">अपनी सोच पर शक करना सीखें</div>
      </div>

      <!-- Scene 5: CTA -->
      <div id="scene-5" class="clip scene-card" data-start="{windows[5][0]}" data-duration="{windows[5][1]}" style="background:rgba(10,14,30,0.72);">
        <div class="cta-box">
          <div style="font-size:44px;font-weight:800;">सोचने से पहले <span style="color:#E63946;">सच</span> जानिए!</div>
          <div style="font-size:32px;font-weight:700;color:#334155;">सबसे बड़ी परेशानी = हमारी अपनी सोच</div>
          <div class="share-btn">📤 किसी Overthinker को शेयर करो</div>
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
