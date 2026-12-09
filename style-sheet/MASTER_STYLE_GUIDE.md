# Viral Reel Master Style Sheet (v2.0 — Deosoft Corporate & Tech Reels)

Decoded frame-by-frame from the 7 reference videos in `style reference/` (`9:16` vertical, `10–14s` high-impact reels).

---

## 1. Frame-by-Frame Reference Breakdown

### Batch A: Motion Graphics & 3D Tech Showcases (`720x1280`, `24 fps`, `10.08s`)
| Video | Visual Theme & Luma | Typography & Color | Pacing & Transitions | Audio (`LUFS` / `TP`) |
| :--- | :--- | :--- | :--- | :--- |
| `3.17.32 PM.mp4` | **Dark Gold Tech** (`YAVG 52.1`): Black/charcoal `#0A0B10` + gold circuit trails + 1–9 service list + Digital India map | Metallic **Gold (`#F5B841`)** 3D display headings + clean white numbered list + cyan icons | 3 major cuts (`3.08s`, `4.50s`, `6.08s`), particle logo intro & outro | `-17.16 LUFS`, `-2.73 dBTP`, `LRA 1.2 LU` |
| `3.17.47 PM.mp4` | **Cinematic Spotlight** (`YAVG 71.7`): Moody office scenes + gold particle logo burst + 3D UI mockups | Crisp white sans/serif centered headlines (`Your Business Deserves Better Technology`) | Smooth beat flow + `6.08s` presenter holographic reveal | `-15.93 LUFS`, `-0.48 dBTP`, `LRA 2.0 LU` |
| `3.18.04 PM.mp4` | **Light 3D SaaS** (`YAVG 182.4`): Bright off-white/lavender `#EEF1F8` + 3D floating shapes & device mockups | Bold **Royal Blue (`#1E3A8A` / `#2563EB`)** + orange accents (`#F97316`) | 3 cuts (`6.63s`, `6.67s`, `8.13s`), clean 3D camera pans | `-15.46 LUFS`, `-0.04 dBTP`, `LRA 1.2 LU` |
| `3.18.28 PM.mp4` | **Cyber Cyan** (`YAVG 62.6`): Deep navy `#07131E` + smart city, AI brain, desktop/mobile mockups | White + **Electric Cyan (`#22D3EE`)** split-color bottom headlines | 3 cuts (`2.88s`, `5.50s`, `8.38s`) every ~2.8s | `-15.23 LUFS`, `0.00 dBTP`, `LRA 2.5 LU` |

### Batch B: Corporate Spokesperson & Branded Overlays (`478x850`, `30 fps`, `~14.1s`)
| Video | Presenter & Framing | Overlay & Typography | Outro Pattern | Audio (`LUFS` / `TP`) |
| :--- | :--- | :--- | :--- | :--- |
| `3.24.02 PM.mp4` | Female corporate presenter in blurred glass office (`YAVG 74.5`) | Top-left Deosoft logo + left-side icon service stack + bottom frosted `Mission: Grow • Scale • Succeed` pill | `10.03s` dark Deosoft card -> dimmed IG `@DEOSOFT_IT_SERVICES_PVT_LTD` outro | `-15.76 LUFS`, `0.12 dBTP`, `2` pauses |
| `3.24.07 PM.mp4` | Male corporate presenter in blurred glass office (`YAVG 85.4`) | Top-left Deosoft logo + bottom-left skewed white/blue tag bars (`Latest Technology`, `Customized Websites`) + right contact stack | `10.03s` dimmed dark overlay + IG icon + `@DEOSOFT_IT_SERVICES_PVT_LTD` | `-13.55 LUFS`, `0.12 dBTP`, `3` pauses |
| `3.24.13 PM.mp4` | Female corporate presenter in blurred glass office (`YAVG 93.3`) | Top-center white Deosoft header pill + clean uncluttered presenter frame | `10.13s` light Deosoft contact card -> dimmed IG `@DEOSOFT_IT_SERVICES_PVT_LTD` outro | `-13.19 LUFS`, `0.12 dBTP`, `2` pauses |

---

## 2. Master Style Rules (Auto-Applied to New Reels)

### A. Brand Identity (Always Include in Outro / Watermark)
- **Brand**: **Deosoft** (`DEOSOFT IT SERVICES PRIVATE LIMITED`)
- **Website**: `https://deosoft.net/`
- **Email**: `info@deosoft.net`
- **Phone**: `+91 9931489693 | +91 9798374814`
- **Instagram**: `@DEOSOFT_IT_SERVICES_PVT_LTD`

### B. Layout & Safe Zones (`1080x1920`, `30fps`, `10–15s`)
1. **Top Brand Zone (`3% – 9%` Y)**: Top-left Deosoft logo badge or centered white brand pill.
2. **Full-Bleed Stage (`0% – 100%` Y)**: Full-screen 9:16 3D motion graphics or corporate spokesperson (keep key subject within `10% – 78%` Y).
3. **Floating Callouts (`25% – 58%` Y)**: Left-aligned icon service list or right-aligned contact stack when presenter is centered.
4. **Caption / Lower-Third Zone (`68% – 86%` Y)**:
   - **Card Highlight (Default)**: Crisp white skewed/rounded bar (`#FFFFFF`) with `#0F172A` text and `#2563EB` accent.
   - **Stroke Pop**: Bold white text (`58px`) with soft drop shadow and `#F5B841` (Gold) or `#22D3EE` (Cyan) keyword highlight.
   - **Lower-Third Progress**: Dark frosted bar (`rgba(10, 14, 24, 0.84)`) with blue-to-cyan progress bar.
5. **Outro CTA Card (Last `2.5s – 4.0s`)**: Dimmed backdrop (`rgba(5, 10, 20, 0.84)` + `blur(6px)`) with Deosoft logo, `Connect with Deosoft Today!`, contact details, and `@DEOSOFT_IT_SERVICES_PVT_LTD`.

### C. Transitions & Sound Design
- **Visual beat change every `2.0s – 3.5s`**, `5-frame` (`167ms`) cross-scale (`0.96 -> 1.0`).
- **Master Audio**: **`-14.5 LUFS`** integrated, True Peak **`<= -0.9 dBTP`**, `48 kHz` stereo.
- **Voiceover (`Edge-TTS`)**: `en-IN-PrabhatNeural` / `en-IN-NeerjaNeural` (or `hi-IN-MadhurNeural` / `hi-IN-SwaraNeural`) at `+5%` rate.
- **BGM Ducking**: `-18 dB` under voiceover with subtle `whoosh` (`-8 dB`), `pop` (`-10 dB`), and `chime` (`-8 dB`) on end card.

---

## 3. Files in This System
- [master-style-sheet.json](file:///d:/Videos/viral-real-studio/style-sheet/master-style-sheet.json) — Machine-readable design tokens, 4 visual themes, brand CTA, & audio/Whisper/TTS presets.
- [master-style.css](file:///d:/Videos/viral-real-studio/style-sheet/master-style.css) — Hyperframes-ready CSS classes, themes, service stacks, skewed tag bars, and outro overlay.
- [apply_style.py](file:///d:/Videos/viral-real-studio/scripts/apply_style.py) — Auto-apply pipeline.
