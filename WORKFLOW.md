# Viral Reel Production Workflow — Complete Technical Guide

End-to-end automated pipeline for decoding viral reference reels into a reusable **Master Style Sheet** and producing `9:16` (`1080x1920`, `30 fps`, `-14.1 LUFS`) viral reels using **Edge-TTS**, **Whisper**, **Hyperframes**, and **FFmpeg**.

---

## 1. Workspace Architecture

```text
d:\Videos\viral-real-studio\
├── raw footage\                  # Input scripts (e.g. idea.txt) or raw video clips
├── style reference\              # Viral benchmark reels (01.mp4, 02.mp4, 03.mp4)
├── style-sheet\                  # Decoded reusable design system
│   ├── master-style-sheet.json   # Design tokens, typography, transitions, audio/Whisper presets
│   ├── master-style.css          # Hyperframes CSS tokens, safe zones & animations
│   └── MASTER_STYLE_GUIDE.md     # Frame-by-frame breakdown of reference reels
├── scripts\
│   └── apply_style.py            # One-command auto-apply CLI for script or raw video
├── compositions\
│   └── <reel-slug>\              # Per-reel Hyperframes project (e.g. ai-job-reel/)
│       ├── build_audio.py        # Edge-TTS + BGM/SFX + -14.1 LUFS mix + Whisper timestamps
│       ├── generate_composition.py # Clean Devanagari alignment + Hyperframes index.html
│       ├── timeline.json         # Beat timestamps & Whisper word chunks
│       ├── master_audio.wav      # Mixed & loudness-normalized audio track
│       ├── master-style.css      # Copied stylesheet for composition
│       └── index.html            # Final Hyperframes composition
├── export\                       # Final mastered MP4 outputs (e.g. ai-job-reel.mp4)
├── .venv\                        # Python 3.15.2 venv (edge-tts, openai-whisper, numpy)
└── package.json                  # Node.js project (hyperframes v0.10.18)
```

---

## 2. Video Engine & Tooling Stack

| Tool | Version / Spec | Role in Pipeline |
| :--- | :--- | :--- |
| **FFmpeg / FFprobe** | `9.1-full_build` (`Gyan.FFmpeg`) | Audio extraction, silence/concat, `loudnorm` mastering (`-14.1 LUFS`), `ebur128` & `ffprobe` QA |
| **Hyperframes** | `0.10.18` (`npx hyperframes`) | Reference measurement (`measure`, `audio`), HTML composition check (`check`), MP4 rendering (`render`) |
| **Edge-TTS** | `7.4.2` (`.venv\Scripts\edge-tts.exe`) | Neural Hindi/Hinglish voiceover (`hi-IN-MadhurNeural` / `hi-IN-SwaraNeural`) |
| **OpenAI Whisper** | `20250625` (`.venv\Scripts\whisper.exe`) | Word-level timestamp extraction (`small` model, `word_timestamps=True`) |

> **Windows PowerShell Note:** If `ffmpeg` / `ffprobe` is not recognized in a fresh shell after `winget` installation, refresh `PATH` in the current session:
> ```powershell
> $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
> ```

---

## 3. End-to-End 6-Phase Workflow (Setup → Export)

### Phase 0: Video Engine Setup (From Scratch)
Run these commands once in `d:\Videos\viral-real-studio` to install and verify all four tools:

1. **Install FFmpeg (`winget`)**:
   ```powershell
   winget install Gyan.FFmpeg --accept-package-agreements --accept-source-agreements --silent
   $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
   ffmpeg -version | Select-Object -First 1
   ```
2. **Initialize Node.js & Install Hyperframes**:
   ```powershell
   npm init -y
   npm install hyperframes
   npx hyperframes --version
   ```
3. **Create Python Virtual Environment & Install Edge-TTS + Whisper**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\pip.exe install edge-tts openai-whisper
   ```
4. **Verify All Tools**:
   ```powershell
   .\.venv\Scripts\edge-tts.exe --version
   .\.venv\Scripts\python.exe -c "import whisper; print('whisper:', whisper.__file__)"
   ```

---

### Phase 1: Decode Style References → Master Style Sheet
1. **Inspect Technical Specs** with `ffprobe`: resolution (`720x1280` 9:16), frame rate (`30 fps`), codec (`h264` + `aac` `44.1 kHz` stereo).
2. **Measure Visual Look & Cuts** with Hyperframes:
   ```powershell
   npx hyperframes measure look "style reference\01.mp4" --json
   npx hyperframes measure cuts "style reference\02.mp4" --json
   ```
3. **Measure Audio & Loudness** with Hyperframes & FFmpeg:
   ```powershell
   npx hyperframes audio "style reference\01.mp4" --json
   ffmpeg -hide_banner -i "style reference\01.mp4" -af "ebur128=framelog=quiet" -f null -
   ```
4. **Master Style Sheet Output** ([master-style-sheet.json](file:///d:/Videos/viral-real-studio/style-sheet/master-style-sheet.json) & [master-style.css](file:///d:/Videos/viral-real-studio/style-sheet/master-style.css)):
   - **Safe Zones (`1080x1920`)**: Top Pill (`4%–11%` Y), Center Stage (`12%–68%` Y), Caption Zone (`69%–86%` Y), Watermark (`88%–93%` Y).
   - **3 Caption Modes**: `strokePop` (bold white + dark shadow + Gold `#F7C531` keyword), `cardHighlight` (white card + Crimson `#E63946` keyword), `lowerThirdProgress` (dark band + top gradient progress bar).
   - **Transitions**: Visual beat change every `3–5s`, `5-frame` (`167ms`) cross-scale entry (`cubic-bezier(0.22, 1, 0.36, 1)`), `0.72` dark overlay dim on CTA.
   - **Audio Target**: `-14.1 LUFS` integrated, True Peak `<= -0.9 dBTP`, `44.1 kHz` stereo.

---

### Phase 2: Input Preparation (`raw footage/`)
Drop your source material into `raw footage\`:
- **Option A — Script-Driven Reel** (like [idea.txt](file:///d:/Videos/viral-real-studio/raw%20footage/idea.txt)): Structured into 5–6 viral story beats:
  1. `Hook` (0–5s)
  2. `Curiosity` (5–15s)
  3. `Reality Check` (15–30s)
  4. `Comparison / Main Message` (30–45s)
  5. `Impact` (45–55s)
  6. `CTA` (55–60s+)
- **Option B — Raw Video Footage**: Place an `.mp4` clip in `raw footage\` to auto-extract audio, transcribe captions, and apply overlays/safe zones.

---

### Phase 3: Voiceover, Sound Design & Whisper Alignment
Implemented in [build_audio.py](file:///d:/Videos/viral-real-studio/compositions/ai-job-reel/build_audio.py):
1. **Edge-TTS Beat Generation**: Synthesizes each story beat separately using `hi-IN-MadhurNeural` at `+6%` rate.
2. **Dramatic Pauses**: Concatenates beat `.wav` files with `0.28s` silence gaps (`anullsrc`) between beats so transitions and SFX land cleanly.
3. **BGM & Beat-Synced SFX**:
   - Generates a subtle dark-tech ambient pad + `0.5s` rhythmic pulse.
   - Places `whoosh` (`0.22s`) and `ding` (`0.45s`) SFX hits at every beat transition timestamp.
4. **Audio Mix & Mastering**: Mixes Voiceover (`1.0`) + BGM/SFX (`0.55`) and normalizes to `-14.1 LUFS` / `-0.9 dBTP` (`44.1 kHz` stereo) into `master_audio.wav`.
5. **Whisper Word Timestamps**: Runs `whisper.load_model("small")` with `language="hi"` and `word_timestamps=True` to produce `timeline.json`.
6. **Clean Devanagari Alignment**: In [generate_composition.py](file:///d:/Videos/viral-real-studio/compositions/ai-job-reel/generate_composition.py), `align_clean_chunks()` maps the exact clean Devanagari words from the script onto Whisper's spoken intervals (`2–4` words per chunk), automatically highlighting the longest power word in Gold (`#F7C531`).

---

### Phase 4: Hyperframes Composition & Validation
Implemented in [generate_composition.py](file:///d:/Videos/viral-real-studio/compositions/ai-job-reel/generate_composition.py):
1. **Root Container**:
   ```html
   <div id="root" class="vr-reel-canvas" data-composition-id="root" data-width="1080" data-height="1920" data-duration="..." data-fps="30">
   ```
2. **Audio Element**: Must have an explicit `id` attribute (`<audio id="main-audio" src="./master_audio.wav" data-start="0"></audio>`), otherwise Hyperframes lint flags `media_missing_id` and renders silent audio.
3. **Timed Elements**: Every scene (`#scene-0`..`#scene-5`) and caption chunk (`#cap-0`..`#cap-N`) uses `class="clip"` with `data-start` and `data-duration`.
4. **GSAP Timeline**: Registered on `window.__timelines["root"] = gsap.timeline({ paused: true })`.
   - Top progress bar uses `tl.fromTo("#prog-fill", { scaleX: 0 }, { scaleX: 1, ... }, 0)` with **no** `transform` in CSS (avoids `gsap_css_transform_conflict`).
   - Scene transitions animate `opacity: 0 -> 1` and `scale: 0.94 -> 1` over `0.167s` (`5 frames`).
5. **Pre-Render Check**:
   ```powershell
   npx hyperframes check compositions\<reel-slug> --json
   ```

---

### Phase 5: Render, Master & QA
1. **Render MP4 via Hyperframes**:
   ```powershell
   npx hyperframes render compositions\<reel-slug> -o export\<reel-slug>-raw.mp4
   ```
2. **Final Loudness Normalization**:
   ```powershell
   ffmpeg -y -i "export\<reel-slug>-raw.mp4" -c:v copy -af "loudnorm=I=-14.1:TP=-0.9:LRA=4" -ar 44100 -ac 2 "export\<reel-slug>.mp4"
   ```
3. **QA Verification**:
   ```powershell
   ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_name,width,height,r_frame_rate -of default=noprint_wrappers=1 "export\<reel-slug>.mp4"
   ffmpeg -hide_banner -i "export\<reel-slug>.mp4" -af "ebur128=framelog=quiet" -f null -
   ```

---

## 4. Quick-Start Commands for Future Reels

### A. One-Command Auto-Apply ([apply_style.py](file:///d:/Videos/viral-real-studio/scripts/apply_style.py))
**From a text script:**
```powershell
.\.venv\Scripts\python.exe scripts\apply_style.py --name reel-05 --script "Aapka script..." --badge "AI Tips" --mode strokePop --handle "@viral.studio"
```
**From raw video footage:**
```powershell
.\.venv\Scripts\python.exe scripts\apply_style.py --name reel-06 --video "raw footage\clip.mp4" --badge "Tech Fact" --mode cardHighlight --handle "@viral.studio"
```

### B. Full Custom Animated Reel (6-Scene Template)
1. Copy `compositions\ai-job-reel\` to `compositions\<new-slug>\`.
2. Update `BEATS` in `build_audio.py` and the 6 SVG/HTML scene blocks in `generate_composition.py`.
3. Run:
   ```powershell
   $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
   .\.venv\Scripts\python.exe compositions\<new-slug>\build_audio.py
   .\.venv\Scripts\python.exe compositions\<new-slug>\generate_composition.py
   npx hyperframes render compositions\<new-slug> -o export\<new-slug>-raw.mp4
   ffmpeg -y -i "export\<new-slug>-raw.mp4" -c:v copy -af "loudnorm=I=-14.1:TP=-0.9:LRA=4" -ar 44100 -ac 2 "export\<new-slug>.mp4"
   Remove-Item "export\<new-slug>-raw.mp4" -Force
   ```

---

## 5. Customizable Variations (`create_reel.py` & `presets/`)

Use [create_reel.py](file:///d:/Videos/viral-real-studio/scripts/create_reel.py) to generate variations from any `idea.txt` by adjusting visual, audio, caption, or pacing parameters via CLI flags or JSON presets in `presets\`:

| Parameter | Values / Example | Effect |
| :--- | :--- | :--- |
| `--preset` | `presets\suspense-male.json`, `presets\fast-card-female.json`, `presets\lower-third-clean.json` | Loads a full variation profile |
| `--theme` | `midnight`, `spotlight`, `crimson`, `emerald`, `daylight` | Changes background gradient & color mood |
| `--accent` | `#F7C531`, `#2EC4B6`, `#38BDF8` | Overrides primary accent / highlight color |
| `--caption-mode` | `strokePop`, `cardHighlight`, `lowerThirdProgress` | Switches subtitle style |
| `--words-per-caption` | `2`, `3`, `4` | Controls caption chunk density |
| `--font-scale` | `0.85` – `1.25` | Scales caption font size |
| `--voice` | `hi-IN-MadhurNeural`, `hi-IN-SwaraNeural`, `en-IN-PrabhatNeural` | Switches Edge-TTS narrator voice |
| `--rate` / `--pitch` | `+12%` / `+2Hz` | Adjusts speaking speed & pitch |
| `--pause` | `0.16` (fast), `0.28` (standard), `0.40` (suspense) | Dramatic pause between story beats |
| `--bgm-style` / `--bgm-volume` | `mystery`, `upbeat`, `minimal`, `none` / `0.0`–`1.0` | Changes BGM mood & bed level |
| `--transition-ms` | `100` (3f), `167` (5f), `300` (9f) | Scene entry transition speed |
| `--resolution` / `--fps` | `1080x1920` / `720x1280`, `30` / `60` | Output resolution & frame rate |
| `--dry-run` | flag | Generates audio, `timeline.json`, and `index.html` without rendering MP4 |

**Example (Fast Female Card Variation):**
```powershell
.\.venv\Scripts\python.exe scripts\create_reel.py --name mind-v2 --idea "raw footage\idea.txt" --preset presets\fast-card-female.json --badge "🧠 दिमागी सच"
```
