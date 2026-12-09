import asyncio
import json
import math
import subprocess
import wave
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
BEATS = [
    ("hook", "अगर आप सोचते हैं कि AI आपकी नौकरी छीन लेगा... तो शायद आप आधी बात जानते हैं!"),
    ("curiosity", "आज AI कुछ ही सेकंड में वो काम कर सकता है, जिसमें इंसान को घंटों लगते थे। कोडिंग, डिजाइनिंग, वीडियो एडिटिंग, कंटेंट राइटिंग... सब कुछ!"),
    ("reality", "लेकिन एक बात समझिए... AI हर इंसान की नौकरी नहीं छीनेगा। बल्कि उन लोगों के लिए खतरा ज्यादा है, जो नई टेक्नोलॉजी सीखना बंद कर देंगे।"),
    ("comparison", "कल दो लोग एक ही कंपनी में काम करेंगे। एक AI के बिना 8 घंटे में काम करेगा, दूसरा AI की मदद से वही काम 2 घंटे में करेगा। अब कंपनी किसे ज्यादा पसंद करेगी?"),
    ("impact", "इसलिए AI से डरिए मत। AI को अपना हथियार बनाइए। सीखिए, प्रयोग कीजिए और खुद को अपग्रेड कीजिए।"),
    ("cta", "याद रखना... भविष्य उनका है जो AI का इस्तेमाल करना जानते हैं। इस वीडियो को उस दोस्त के साथ शेयर करो जिसे ये बात जाननी चाहिए!"),
]

VOICE = "hi-IN-MadhurNeural"
RATE = "+6%"
PAUSE_SEC = 0.28


async def gen_beats():
    import edge_tts

    for idx, (key, text) in enumerate(BEATS):
        mp3 = OUT / f"beat_{idx}_{key}.mp3"
        comm = edge_tts.Communicate(text, voice=VOICE, rate=RATE)
        await comm.save(str(mp3))


def get_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def synth_sfx_and_bgm(beat_starts: list[float], total_dur: float, out_wav: Path):
    sr = 44100
    n = int(total_dur * sr)
    t = np.linspace(0, total_dur, n, endpoint=False)

    # Subtle ambient dark-tech pad + gentle pulse (kept low for -20dB bed)
    bgm = (
        0.035 * np.sin(2 * math.pi * 110 * t)
        + 0.025 * np.sin(2 * math.pi * 164.81 * t)
        + 0.015 * np.sin(2 * math.pi * 220 * t) * (0.6 + 0.4 * np.sin(2 * math.pi * 0.5 * t))
    )
    # Soft rhythmic tick every 0.5s
    tick_env = np.exp(-((t % 0.5) * 45.0))
    bgm += 0.02 * tick_env * np.sin(2 * math.pi * 880 * t)

    sfx = np.zeros(n, dtype=np.float64)

    def add_whoosh(center_t: float):
        dur = 0.22
        i0 = max(0, int((center_t - dur / 2) * sr))
        i1 = min(n, i0 + int(dur * sr))
        if i1 <= i0:
            return
        lt = np.linspace(0, 1, i1 - i0)
        env = np.sin(math.pi * lt) ** 1.5
        rng = np.random.default_rng(42)
        noise = rng.normal(0, 1, i1 - i0)
        # Simple lowpass-ish sweep via sine-modulated carrier + noise
        sweep = np.sin(2 * math.pi * (220 + 600 * lt) * lt * dur)
        sfx[i0:i1] += 0.18 * env * (0.6 * noise + 0.4 * sweep)

    def add_ding(start_t: float, freq: float = 1046.5):
        dur = 0.45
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


def main():
    asyncio.run(gen_beats())

    # Convert each beat mp3 to 44100Hz mono wav and concat with 0.28s silence
    silence_wav = OUT / "silence.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=mono", "-t", str(PAUSE_SEC), str(silence_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    beat_timeline = []
    cur = 0.0
    concat_list = OUT / "concat.txt"
    lines = []
    for idx, (key, text) in enumerate(BEATS):
        mp3 = OUT / f"beat_{idx}_{key}.mp3"
        wav = OUT / f"beat_{idx}_{key}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mp3), "-ar", "44100", "-ac", "1", str(wav)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        d = get_duration(wav)
        beat_timeline.append({"index": idx, "key": key, "start": round(cur, 3), "end": round(cur + d, 3), "text": text})
        lines.append(f"file '{wav.name}'")
        cur += d
        if idx < len(BEATS) - 1:
            lines.append(f"file '{silence_wav.name}'")
            cur += PAUSE_SEC

    concat_list.write_text("\n".join(lines), encoding="utf-8")
    vo_wav = OUT / "voiceover.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(vo_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    total_dur = get_duration(vo_wav) + 0.6
    bed_wav = OUT / "bgm_sfx.wav"
    synth_sfx_and_bgm([b["start"] for b in beat_timeline], total_dur, bed_wav)

    # Mix VO (1.0) + BGM/SFX (0.55) into master_audio.wav
    master_wav = OUT / "master_audio.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(vo_wav), "-i", str(bed_wav),
            "-filter_complex", "[0:a]volume=1.0[v];[1:a]volume=0.55[b];[v][b]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14.1:TP=-0.9:LRA=4[out]",
            "-map", "[out]", "-ar", "44100", "-ac", "2", str(master_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

    # Transcribe VO with Whisper for word-level timestamps
    import whisper
    model = whisper.load_model("small")
    res = model.transcribe(str(vo_wav), language="hi", word_timestamps=True)
    words = []
    for seg in res.get("segments", []):
        for w in seg.get("words", []):
            txt = w["word"].strip()
            if txt:
                words.append({"word": txt, "start": round(float(w["start"]), 3), "end": round(float(w["end"]), 3)})

    chunks = []
    max_words = 4
    for i in range(0, len(words), max_words):
        grp = words[i : i + max_words]
        if not grp:
            continue
        hl = max(range(len(grp)), key=lambda j: len(grp[j]["word"]))
        chunks.append({
            "start": grp[0]["start"],
            "end": grp[-1]["end"],
            "words": [g["word"] for g in grp],
            "highlightIndex": hl,
        })

    meta = {"duration": round(total_dur, 3), "beats": beat_timeline, "chunks": chunks}
    (OUT / "timeline.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Done! duration={total_dur:.2f}s, beats={len(beat_timeline)}, caption_chunks={len(chunks)}")


if __name__ == "__main__":
    main()
