"""Build Deosoft Custom AI & Agents Viral Reel from raw footage/idea.txt, logo.png & images."""

import asyncio
import html
import json
import math
import os
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
RAW_DIR = ROOT / "raw footage"
STYLE_JSON = ROOT / "style-sheet" / "master-style-sheet.json"
STYLE_CSS = ROOT / "style-sheet" / "master-style.css"
OUT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = OUT_DIR / "assets"
EXPORT_DIR = ROOT / "export"

SCENES = [
    {
        "id": "hook",
        "tag": "THE HOOK",
        "headline": "STOP WASTING TIME ON REPETITIVE TASKS!",
        "voiceover": "क्या आपका बिजनेस आज भी उन्हीं repetitive tasks में अपना कीमती समय बर्बाद कर रहा है?",
        "theme": "darkGoldTech",
    },
    {
        "id": "problem",
        "tag": "THE PROBLEM",
        "headline": "Too Much Work. Too Little Time.",
        "voiceover": "Customer support, data management, reporting और daily operations, हर काम के लिए अलग-अलग लोगों और घंटों की मेहनत क्यों?",
        "theme": "darkGoldTech",
    },
    {
        "id": "solution",
        "tag": "THE SOLUTION",
        "headline": "INTRODUCING DEOSOFT CUSTOM AI & AGENTS",
        "voiceover": "अब अपनी business requirements के अनुसार बनाइए अपना Custom AI और Intelligent AI Agents, जो आपके business knowledge को समझें और आपके workflows को smarter बनाएं।",
        "theme": "cyberCyan",
    },
    {
        "id": "agents",
        "tag": "AI CAPABILITIES",
        "headline": "YOUR NEED. YOUR AI.",
        "voiceover": "Customer Support Agent, HR Assistant, Document Processing Agent, Data Analysis Agent या Automated Workflow Agent, आपकी जरूरत, आपका AI!",
        "theme": "cyberCyan",
    },
    {
        "id": "transform",
        "tag": "TRANSFORMATION",
        "headline": "WORK SMARTER. GROW FASTER.",
        "voiceover": "Reduce manual effort. Improve productivity. Make smarter decisions. और अपने बिजनेस को दें AI-powered growth की नई दिशा।",
        "theme": "cyberCyan",
    },
    {
        "id": "cta",
        "tag": "DEOSOFT AI",
        "headline": "DEOSOFT CUSTOM AI & AGENTS",
        "voiceover": "Deosoft Custom AI & Agents, AI that works the way your business works. आज ही अपने business के लिए अपना Custom AI बनवाएं!",
        "theme": "cyberCyan",
    },
]


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


async def generate_tts(voice: str, rate: str, pitch: str) -> None:
    import edge_tts

    for idx, sc in enumerate(SCENES):
        mp3 = OUT_DIR / f"scene_{idx}.mp3"
        comm = edge_tts.Communicate(sc["voiceover"], voice=voice, rate=rate, pitch=pitch)
        await comm.save(str(mp3))


def synth_bgm_and_sfx(beat_starts: list[float], total_dur: float, out_wav: Path) -> None:
    sr = 48000
    n = int(total_dur * sr)
    t = np.linspace(0, total_dur, n, endpoint=False)

    # Corporate-tech upbeat synth pulse (clean sub + soft arpeggio shimmer)
    bgm = (
        0.032 * np.sin(2 * math.pi * 110.0 * t)
        + 0.022 * np.sin(2 * math.pi * 164.81 * t)
        + 0.016 * np.exp(-((t % 0.25) * 28.0)) * np.sin(2 * math.pi * 440.0 * t)
        + 0.012 * np.exp(-(((t + 0.125) % 0.5) * 32.0)) * np.sin(2 * math.pi * 659.25 * t)
    )

    sfx = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(7)

    def add_whoosh(center_t: float):
        dur = 0.22
        i0 = max(0, int((center_t - dur / 2) * sr))
        i1 = min(n, i0 + int(dur * sr))
        if i1 <= i0:
            return
        lt = np.linspace(0, 1, i1 - i0)
        env = np.sin(math.pi * lt) ** 1.5
        noise = rng.normal(0, 1, i1 - i0)
        sweep = np.sin(2 * math.pi * (240 + 680 * lt) * lt * dur)
        sfx[i0:i1] += 0.18 * env * (0.55 * noise + 0.45 * sweep)

    def add_ding(start_t: float, freq: float = 1046.5):
        dur = 0.45
        i0 = max(0, int(start_t * sr))
        i1 = min(n, i0 + int(dur * sr))
        if i1 <= i0:
            return
        lt = np.linspace(0, dur, i1 - i0)
        env = np.exp(-lt * 8.0)
        sfx[i0:i1] += 0.20 * env * (
            np.sin(2 * math.pi * freq * lt) + 0.35 * np.sin(2 * math.pi * freq * 1.5 * lt)
        )

    add_ding(0.05, 880.0)
    for idx, bt in enumerate(beat_starts[1:], 1):
        add_whoosh(max(0.05, bt - 0.06))
        add_ding(bt + 0.03, 1318.5 if idx == len(beat_starts) - 1 else 1046.5)

    mix = np.clip(bgm + sfx, -0.95, 0.95)
    pcm = (mix * 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def align_clean_chunks(beats: list[dict], whisper_words: list[dict], max_words: int = 4) -> list[dict]:
    clean_chunks = []
    for b in beats:
        b_start, b_end = b["start"], b["end"]
        words = [w for w in b["voiceover"].replace("...", " ").split() if w]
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
            hl = max(range(len(grp)), key=lambda j: len(grp[j].strip("।,!?.—")))
            clean_chunks.append(
                {
                    "start": round(t0, 3),
                    "end": round(t1, 3),
                    "words": grp,
                    "highlightIndex": hl,
                }
            )
    return clean_chunks


def stage_assets() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    mapping = {
        "logo.png": "logo.png",
        "Chatbot AI Custom — Asistent Virtual pentru Afacerea Ta _ Natix.jpg": "bg_chatbot.jpg",
        "Construire son premier agent IA avec n8n _ tutoriel complet 2026 · Revolia.jpg": "bg_agents.jpg",
        "The Future of Agentic AI in Commercial Real Estate.jpg": "bg_office_ai.jpg",
        "Horizon Logo Reveal by Rustam - After Effects Templates _ Motion Array.jpg": "bg_outro.jpg",
    }
    for src_name, dst_name in mapping.items():
        src = RAW_DIR / src_name
        if not src.exists():
            raise FileNotFoundError(f"Missing raw asset: {src}")
        shutil.copy2(src, ASSETS_DIR / dst_name)


def build_html(style: dict, beats: list[dict], chunks: list[dict], total_dur: float) -> None:
    shutil.copy2(STYLE_CSS, OUT_DIR / "master-style.css")
    brand = style["brand"]
    fps = style["canvas"]["fps"]
    phones_str = " | ".join(brand["phones"])

    scene_durs = []
    for idx, b in enumerate(beats):
        nxt = beats[idx + 1]["start"] if idx + 1 < len(beats) else total_dur
        scene_durs.append(round(max(0.5, nxt - b["start"]), 3))

    outro_start = beats[-1]["start"]

    cap_divs = []
    for idx, c in enumerate(chunks):
        dur = round(max(0.25, c["end"] - c["start"]), 3)
        inner = " ".join(
            f'<span class="hl">{html.escape(w)}</span>' if j == c["highlightIndex"] else html.escape(w)
            for j, w in enumerate(c["words"])
        )
        cap_divs.append(
            f'      <div id="cap-{idx}" class="clip vr-caption-stroke vr-anim-pop" data-start="{c["start"]}" data-duration="{dur}" style="display:flex;align-items:center;justify-content:center;gap:12px;flex-wrap:wrap;">{inner}</div>'
        )
    caps_html = "\n".join(cap_divs)

    doc = f"""<!doctype html>
<html lang="hi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=1080, initial-scale=1" />
  <link rel="stylesheet" href="./master-style.css" />
  <script src="https://cdn.jsdelivr.net/npm/gsap@3/dist/gsap.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/gsap@3/dist/gsap.min.js"></script>
  <style>
    .top-brand-pill {{
      display: inline-flex;
      align-items: center;
      gap: 16px;
      background: rgba(255, 255, 255, 0.94);
      padding: 10px 28px;
      border-radius: 999px;
      box-shadow: 0 8px 26px rgba(0, 0, 0, 0.4);
    }}
    .top-brand-pill img {{
      height: 46px;
      width: auto;
      display: block;
    }}
    .top-brand-tag {{
      background: #0f172a;
      color: #22d3ee;
      font-size: 22px;
      font-weight: 800;
      padding: 6px 16px;
      border-radius: 999px;
      letter-spacing: 0.8px;
    }}
    .scene-layer {{
      position: absolute;
      inset: 0;
      opacity: 0;
      pointer-events: none;
      overflow: hidden;
    }}
    .bg-photo {{
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: cover;
      transform-origin: center center;
    }}
    .bg-vignette {{
      position: absolute;
      inset: 0;
      background: linear-gradient(180deg, rgba(7,19,30,0.72) 0%, rgba(7,19,30,0.34) 38%, rgba(7,19,30,0.45) 65%, rgba(7,19,30,0.92) 100%);
    }}
    .scene-headline-wrap {{
      position: absolute;
      top: 12.5%;
      left: 6%;
      right: 6%;
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      gap: 12px;
      z-index: 22;
    }}
    .scene-kicker {{
      background: rgba(34, 211, 238, 0.16);
      border: 1px solid rgba(34, 211, 238, 0.45);
      color: #22d3ee;
      font-size: 24px;
      font-weight: 800;
      padding: 6px 20px;
      border-radius: 999px;
      letter-spacing: 1.4px;
    }}
    .scene-kicker.gold {{
      background: rgba(245, 184, 65, 0.16);
      border-color: rgba(245, 184, 65, 0.5);
      color: #f5b841;
    }}
    .scene-headline {{
      font-size: 52px;
      font-weight: 800;
      line-height: 1.15;
      color: #ffffff;
      text-shadow: 0 6px 24px rgba(0,0,0,0.85);
    }}
    .chaos-grid {{
      position: absolute;
      top: 29%;
      left: 7%;
      right: 7%;
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 22px;
      z-index: 20;
    }}
    .chaos-card {{
      background: rgba(15, 23, 42, 0.88);
      border: 1.5px solid rgba(245, 184, 65, 0.4);
      border-radius: 20px;
      padding: 24px;
      box-shadow: 0 12px 30px rgba(0,0,0,0.45);
    }}
    .chaos-card.alert {{
      border-color: rgba(239, 68, 68, 0.65);
    }}
    .chaos-badge {{
      display: inline-block;
      font-size: 22px;
      font-weight: 800;
      color: #0a0b10;
      background: #f5b841;
      padding: 4px 14px;
      border-radius: 999px;
      margin-bottom: 12px;
    }}
    .chaos-card.alert .chaos-badge {{
      background: #ef4444;
      color: #ffffff;
    }}
    .chaos-title {{
      font-size: 32px;
      font-weight: 700;
      color: #ffffff;
      margin-bottom: 8px;
    }}
    .chaos-sub {{
      font-size: 24px;
      color: #cbd5e1;
    }}
    .problem-center {{
      position: absolute;
      top: 30%;
      left: 7%;
      right: 7%;
      display: flex;
      flex-direction: column;
      gap: 20px;
      z-index: 20;
    }}
    .tab-bar {{
      background: rgba(15, 23, 42, 0.92);
      border: 1.5px solid rgba(245, 184, 65, 0.45);
      border-radius: 18px;
      padding: 22px 28px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 30px;
      font-weight: 700;
    }}
    .tab-count {{
      background: #ef4444;
      color: #fff;
      padding: 6px 18px;
      border-radius: 999px;
      font-size: 26px;
      font-weight: 800;
    }}
    .agent-list {{
      position: absolute;
      top: 28%;
      left: 7%;
      right: 7%;
      display: flex;
      flex-direction: column;
      gap: 18px;
      z-index: 22;
    }}
    .agent-pill {{
      display: flex;
      align-items: center;
      gap: 18px;
      background: rgba(7, 19, 30, 0.86);
      border: 1.5px solid rgba(34, 211, 238, 0.55);
      border-radius: 18px;
      padding: 18px 26px;
      font-size: 33px;
      font-weight: 700;
      color: #ffffff;
      box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
      backdrop-filter: blur(8px);
    }}
    .agent-dot {{
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: #22d3ee;
      box-shadow: 0 0 14px #22d3ee;
      flex-shrink: 0;
    }}
    .kpi-row {{
      position: absolute;
      top: 32%;
      left: 6%;
      right: 6%;
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 16px;
      z-index: 22;
    }}
    .kpi-card {{
      background: rgba(7, 19, 30, 0.86);
      border: 1.5px solid rgba(34, 211, 238, 0.5);
      border-radius: 20px;
      padding: 24px 14px;
      text-align: center;
      backdrop-filter: blur(8px);
    }}
    .kpi-val {{
      font-size: 46px;
      font-weight: 800;
      color: #22d3ee;
      margin-bottom: 6px;
    }}
    .kpi-lbl {{
      font-size: 22px;
      font-weight: 600;
      color: #e2e8f0;
    }}
    .outro-card {{
      background: rgba(7, 15, 28, 0.88);
      border: 2px solid rgba(34, 211, 238, 0.55);
      border-radius: 32px;
      padding: 46px 38px;
      width: 92%;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 20px;
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.65);
      backdrop-filter: blur(12px);
    }}
    .outro-logo-wrap {{
      background: rgba(255, 255, 255, 0.96);
      padding: 18px 34px;
      border-radius: 22px;
      box-shadow: 0 10px 30px rgba(34, 211, 238, 0.35);
    }}
    .outro-logo-wrap img {{
      height: 86px;
      width: auto;
      display: block;
    }}
    .outro-title {{
      font-size: 42px;
      font-weight: 800;
      color: #ffffff;
      line-height: 1.2;
    }}
    .outro-sub {{
      font-size: 30px;
      font-weight: 700;
      color: #22d3ee;
    }}
    .outro-cta {{
      background: linear-gradient(90deg, #2563eb, #22d3ee);
      color: #07131e;
      font-size: 32px;
      font-weight: 800;
      padding: 14px 34px;
      border-radius: 999px;
    }}
    .outro-info {{
      font-size: 26px;
      font-weight: 600;
      color: #e2e8f0;
      line-height: 1.55;
    }}
    .outro-ig {{
      margin-top: 6px;
      background: rgba(255, 255, 255, 0.1);
      border: 1px solid rgba(255, 255, 255, 0.25);
      padding: 10px 24px;
      border-radius: 999px;
      font-size: 24px;
      font-weight: 700;
      color: #f5b841;
    }}
    .caption-pill-wrap {{
      position: absolute;
      bottom: 12.5%;
      left: 6%;
      right: 6%;
      display: flex;
      justify-content: center;
      z-index: 45;
    }}
  </style>
</head>
<body>
  <div id="root" class="vr-reel-canvas theme-cyber" data-composition-id="root" data-width="1080" data-height="1920" data-duration="{total_dur:.2f}" data-fps="{fps}">
    <audio id="main-audio" src="./master_audio.wav" data-start="0"></audio>

    <div id="top-brand" class="clip vr-top-pill-wrap" data-start="0" data-duration="{outro_start}">
      <div class="top-brand-pill">
        <img id="top-logo-img" src="./assets/logo.png" alt="Deosoft" />
        <span class="top-brand-tag">CUSTOM AI &amp; AGENTS</span>
      </div>
    </div>

    <div class="vr-stage">
      <!-- Scene 0: Hook -->
      <div id="scene-0" class="clip scene-layer" data-start="{beats[0]['start']}" data-duration="{scene_durs[0]}" style="background: radial-gradient(circle at 50% 35%, #1c1917 0%, #0a0b10 80%);">
        <div class="scene-headline-wrap">
          <div class="scene-kicker gold">REPETITIVE TASKS?</div>
          <div class="scene-headline">STOP WASTING TIME ON <span style="color:#f5b841;">REPETITIVE TASKS!</span></div>
        </div>
        <div class="chaos-grid">
          <div class="chaos-card alert"><div class="chaos-badge">URGENT</div><div class="chaos-title">412 Unread Emails</div><div class="chaos-sub">Manual replies delayed</div></div>
          <div class="chaos-card"><div class="chaos-badge">PENDING</div><div class="chaos-title">Daily Excel Reports</div><div class="chaos-sub">3+ hrs wasted daily</div></div>
          <div class="chaos-card"><div class="chaos-badge">QUEUE</div><div class="chaos-title">Support Tickets</div><div class="chaos-sub">Slow response time</div></div>
          <div class="chaos-card alert"><div class="chaos-badge">OVERLOAD</div><div class="chaos-title">Data Entry</div><div class="chaos-sub">Human error risk</div></div>
        </div>
      </div>

      <!-- Scene 1: Problem -->
      <div id="scene-1" class="clip scene-layer" data-start="{beats[1]['start']}" data-duration="{scene_durs[1]}" style="background: radial-gradient(circle at 50% 35%, #1e1b2e 0%, #0a0b10 80%);">
        <div class="scene-headline-wrap">
          <div class="scene-kicker gold">THE BOTTLENECK</div>
          <div class="scene-headline">Too Much Work. <span style="color:#f5b841;">Too Little Time.</span></div>
        </div>
        <div class="problem-center">
          <div class="tab-bar"><span>Customer Support Queue</span><span class="tab-count">99+ Open</span></div>
          <div class="tab-bar"><span>Data Management &amp; Sync</span><span class="tab-count">47 Tabs</span></div>
          <div class="tab-bar"><span>Manual Reporting</span><span class="tab-count">4 Hrs/Day</span></div>
          <div class="tab-bar"><span>Daily Operations</span><span class="tab-count">Delayed</span></div>
        </div>
      </div>

      <!-- Scene 2: Solution (Chatbot Image) -->
      <div id="scene-2" class="clip scene-layer" data-start="{beats[2]['start']}" data-duration="{scene_durs[2]}">
        <img id="img-2" class="bg-photo" src="./assets/bg_chatbot.jpg" alt="Custom AI Chatbot" />
        <div class="bg-vignette"></div>
        <div class="scene-headline-wrap">
          <div class="scene-kicker">THE SOLUTION</div>
          <div class="scene-headline">INTRODUCING <span style="color:#22d3ee;">DEOSOFT CUSTOM AI</span> &amp; AGENTS</div>
        </div>
      </div>

      <!-- Scene 3: Capabilities (Agents Workflow Image + Pop List) -->
      <div id="scene-3" class="clip scene-layer" data-start="{beats[3]['start']}" data-duration="{scene_durs[3]}">
        <img id="img-3" class="bg-photo" src="./assets/bg_agents.jpg" alt="AI Agents" />
        <div class="bg-vignette"></div>
        <div class="scene-headline-wrap">
          <div class="scene-kicker">WHAT AI AGENTS DO</div>
          <div class="scene-headline">Your Need. <span style="color:#22d3ee;">Your Custom AI.</span></div>
        </div>
        <div class="agent-list">
          <div id="ag-0" class="agent-pill"><span class="agent-dot"></span>AI Customer Support</div>
          <div id="ag-1" class="agent-pill"><span class="agent-dot"></span>AI HR Assistant</div>
          <div id="ag-2" class="agent-pill"><span class="agent-dot"></span>Smart Document Processing</div>
          <div id="ag-3" class="agent-pill"><span class="agent-dot"></span>Intelligent Data Analysis</div>
          <div id="ag-4" class="agent-pill"><span class="agent-dot"></span>Business Process Automation</div>
        </div>
      </div>

      <!-- Scene 4: Business Transformation (Office AI Image + KPIs) -->
      <div id="scene-4" class="clip scene-layer" data-start="{beats[4]['start']}" data-duration="{scene_durs[4]}">
        <img id="img-4" class="bg-photo" src="./assets/bg_office_ai.jpg" alt="AI Transformation" />
        <div class="bg-vignette"></div>
        <div class="scene-headline-wrap">
          <div class="scene-kicker">AI-POWERED GROWTH</div>
          <div class="scene-headline">WORK SMARTER. <span style="color:#f5b841;">GROW FASTER.</span></div>
        </div>
        <div class="kpi-row">
          <div class="kpi-card"><div class="kpi-val">3x</div><div class="kpi-lbl">Productivity</div></div>
          <div class="kpi-card"><div class="kpi-val">24/7</div><div class="kpi-lbl">AI Operations</div></div>
          <div class="kpi-card"><div class="kpi-val">-80%</div><div class="kpi-lbl">Manual Effort</div></div>
        </div>
      </div>

      <!-- Scene 5: Brand & CTA Outro (Horizon Tech BG + Deosoft Logo + Contact) -->
      <div id="scene-5" class="clip scene-layer" data-start="{beats[5]['start']}" data-duration="{scene_durs[5]}">
        <img id="img-5" class="bg-photo" src="./assets/bg_outro.jpg" alt="Tech Background" style="filter: blur(6px) brightness(0.55);" />
        <div class="vr-outro-overlay" style="background: rgba(5, 10, 20, 0.62);">
          <div class="outro-card">
            <div class="outro-logo-wrap"><img id="outro-logo-img" src="./assets/logo.png" alt="Deosoft" /></div>
            <div class="outro-title">DEOSOFT CUSTOM AI &amp; AGENTS</div>
            <div class="outro-sub">Your Business. Your AI. Your Rules.</div>
            <div class="outro-cta">Let's Build Your AI Future.</div>
            <div class="outro-info">
              <div>{html.escape(brand["website"])}</div>
              <div>{html.escape(brand["email"])}</div>
              <div>{html.escape(phones_str)}</div>
            </div>
            <div class="outro-ig">{html.escape(brand["instagramHandle"])}</div>
          </div>
        </div>
      </div>
    </div>

    <div class="caption-pill-wrap">
{caps_html}
    </div>

    <div id="wm" class="clip vr-watermark" data-start="0" data-duration="{outro_start}">
      <div class="vr-watermark-pill">{html.escape(brand["instagramHandle"])}</div>
    </div>
  </div>

  <script>
    const tl = gsap.timeline({{ paused: true }});
    const beatStarts = {json.dumps([b["start"] for b in beats])};
    const sceneDurs = {json.dumps(scene_durs)};

    beatStarts.forEach((st, idx) => {{
      tl.fromTo(`#scene-${{idx}}`, {{ opacity: 0, scale: 0.96 }}, {{ opacity: 1, scale: 1, duration: 0.167, ease: "power3.out" }}, st);
    }});

    tl.fromTo("#img-2", {{ scale: 1.02 }}, {{ scale: 1.10, duration: sceneDurs[2], ease: "none" }}, beatStarts[2]);
    tl.fromTo("#img-3", {{ scale: 1.04 }}, {{ scale: 1.10, duration: sceneDurs[3], ease: "none" }}, beatStarts[3]);
    tl.fromTo("#img-4", {{ scale: 1.10, xPercent: -2 }}, {{ scale: 1.10, xPercent: 2, duration: sceneDurs[4], ease: "none" }}, beatStarts[4]);

    for (let k = 0; k < 5; k++) {{
      const appearAt = beatStarts[3] + k * (sceneDurs[3] * 0.16);
      tl.fromTo(`#ag-${{k}}`, {{ opacity: 0, y: 24 }}, {{ opacity: 1, y: 0, duration: 0.22, ease: "power2.out" }}, appearAt);
    }}

    window.__timelines = window.__timelines || {{}};
    window.__timelines["root"] = tl;
  </script>
</body>
</html>
"""
    (OUT_DIR / "index.html").write_text(doc, encoding="utf-8")


def main() -> None:
    style = json.loads(STYLE_JSON.read_text(encoding="utf-8"))
    stage_assets()

    asyncio.run(generate_tts(voice="hi-IN-MadhurNeural", rate="+5%", pitch="+0Hz"))

    pause_sec = 0.25
    silence_wav = OUT_DIR / "silence.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(pause_sec), str(silence_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    cur = 0.0
    beats = []
    concat_lines = []
    for idx, sc in enumerate(SCENES):
        wav = OUT_DIR / f"scene_{idx}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(OUT_DIR / f"scene_{idx}.mp3"), "-ar", "44100", "-ac", "1", str(wav)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        d = ffprobe_duration(wav)
        beats.append({**sc, "index": idx, "start": round(cur, 3), "end": round(cur + d, 3)})
        concat_lines.append(f"file '{wav.name}'")
        cur += d
        if idx < len(SCENES) - 1:
            concat_lines.append(f"file '{silence_wav.name}'")
            cur += pause_sec

    (OUT_DIR / "concat.txt").write_text("\n".join(concat_lines), encoding="utf-8")
    vo_wav = OUT_DIR / "voiceover.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(OUT_DIR / "concat.txt"), "-c", "copy", str(vo_wav)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    total_dur = ffprobe_duration(vo_wav) + 1.2
    bed_wav = OUT_DIR / "bgm_sfx.wav"
    synth_bgm_and_sfx([b["start"] for b in beats], total_dur, bed_wav)

    master_wav = OUT_DIR / "master_audio.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(vo_wav),
            "-i",
            str(bed_wav),
            "-filter_complex",
            "[0:a]volume=1.0[v];[1:a]volume=0.55[b];[v][b]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14.5:TP=-0.9:LRA=4[out]",
            "-map",
            "[out]",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(master_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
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
    chunks = align_clean_chunks(beats, w_words, max_words=4)

    (OUT_DIR / "timeline.json").write_text(
        json.dumps({"duration": round(total_dur, 3), "beats": beats, "chunks": chunks}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    build_html(style, beats, chunks, total_dur)
    print(f"Prepared composition: {OUT_DIR} ({total_dur:.2f}s, {len(chunks)} captions)")

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    raw_mp4 = EXPORT_DIR / "deosoft-custom-ai-reel-raw.mp4"
    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"
    subprocess.run([npx_cmd, "hyperframes", "render", str(OUT_DIR), "-o", str(raw_mp4)], check=True)

    final_mp4 = EXPORT_DIR / "deosoft-custom-ai-reel.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_mp4),
            "-c:v",
            "copy",
            "-af",
            "loudnorm=I=-14.5:TP=-0.9:LRA=4",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(final_mp4),
        ],
        check=True,
    )
    raw_mp4.unlink(missing_ok=True)
    print(f"Exported: {final_mp4}")


if __name__ == "__main__":
    main()
