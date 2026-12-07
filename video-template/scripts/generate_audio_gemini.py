import json
import os
import re
import subprocess
import sys
import time
from datetime import timedelta
from pathlib import Path

FFMPEG_BIN = str(
    Path.home()
    / "AppData"
    / "Local"
    / "Microsoft"
    / "WinGet"
    / "Packages"
    / "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
    / "ffmpeg-9.1-full_build"
    / "bin"
)
os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ.get("PATH", "")

# Reuse Gemini TTS engine from gemini-hindi-tts-studio
TTS_STUDIO_DIR = Path(r"C:\YT_Project\YT_3\YT_3\gemini-hindi-tts-studio")
sys.path.insert(0, str(TTS_STUDIO_DIR))

from dotenv import load_dotenv
load_dotenv(TTS_STUDIO_DIR / ".env")

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
import srt
from pydub import AudioSegment

from tts_engine import MODEL_ID, get_api_key, synthesize_chunk_to_mp3
from google import genai

AudioSegment.converter = os.path.join(FFMPEG_BIN, "ffmpeg.exe")
AudioSegment.ffprobe = os.path.join(FFMPEG_BIN, "ffprobe.exe")

PROJECT_DIR = Path(r"C:\YT_Project\YT_3\YT_3\projects\bhasmasur-aur-mohini")
MANIFEST_PATH = PROJECT_DIR / "manifest.json"
AUDIO_DIR = PROJECT_DIR / "audio"
SFX_DIR = PROJECT_DIR / "assets" / "sfx"
MUSIC_DIR = PROJECT_DIR / "assets" / "music"
OUTPUT_DIR = PROJECT_DIR / "output"

SR = 44100


def trim_silence(samples: np.ndarray, sr: int, top_db: float = 40.0, pad_start: float = 0.04, pad_end: float = 0.08):
    if len(samples) == 0:
        return samples, 0.0
    amp = np.abs(samples)
    peak = np.max(amp)
    if peak < 1e-6:
        return samples, 0.0
    thresh = peak * (10 ** (-top_db / 20.0))
    idx = np.where(amp > thresh)[0]
    if len(idx) == 0:
        return samples, 0.0
    start_idx = max(0, idx[0] - int(pad_start * sr))
    end_idx = min(len(samples), idx[-1] + int(pad_end * sr))
    return samples[start_idx:end_idx], start_idx / sr


def normalize_wav(in_wav: Path, out_wav: Path, target_lufs: float = -16.0):
    data, rate = sf.read(str(in_wav), dtype="float64")
    meter = pyln.Meter(rate)
    loudness = meter.integrated_loudness(data)
    if np.isfinite(loudness):
        normalized = pyln.normalize.loudness(data, loudness, target_lufs)
    else:
        normalized = data
    peak = np.max(np.abs(normalized))
    if peak > 0.89:
        normalized = normalized * (0.89 / peak)
    sf.write(str(out_wav), normalized, rate, subtype="PCM_16")
    return len(normalized) / rate


def align_words_proportional(script_text: str, total_audio_dur: float, whisper_words=None):
    raw_words = script_text.strip().split()
    if not raw_words:
        return []
    if whisper_words and len(whisper_words) >= len(raw_words) * 0.6:
        # Map whisper timestamps evenly onto script words
        timings = []
        n = len(raw_words)
        m = len(whisper_words)
        for i, w in enumerate(raw_words):
            wi = min(m - 1, int(i * m / n))
            st = max(0.0, float(whisper_words[wi]["start"]))
            en = min(total_audio_dur, float(whisper_words[wi]["end"]))
            if i > 0 and st < timings[-1]["end"]:
                st = timings[-1]["end"]
            if en <= st:
                en = min(total_audio_dur, st + 0.14)
            timings.append({"word": w, "start": round(st, 3), "end": round(en, 3)})
        return timings

    weights = [max(1, len(re.sub(r"[।,\.\?\!]", "", w))) for w in raw_words]
    total_w = sum(weights)
    cur = 0.04
    usable = max(0.2, total_audio_dur - 0.10)
    timings = []
    for w, wt in zip(raw_words, weights):
        dur = usable * (wt / total_w)
        timings.append({"word": w, "start": round(cur, 3), "end": round(cur + dur, 3)})
        cur += dur
    return timings


def generate_sfx():
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    dur = 1.1
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    phase = 2 * np.pi * np.cumsum(115 * np.exp(-t * 14) + 46) / SR
    drum = np.sin(phase) * np.exp(-t * 4.5)
    snap = np.random.randn(len(t)) * np.exp(-t * 35) * 0.25
    sig = drum * 0.85 + snap
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.85
    sf.write(str(SFX_DIR / "dhol_impact.wav"), sig, SR, subtype="PCM_16")

    dur = 0.75
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    low = np.convolve(np.random.randn(len(t)), np.ones(45) / 45.0, mode="same")
    sig = low * (np.sin(np.pi * t / dur) ** 1.6)
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.55
    sf.write(str(SFX_DIR / "whoosh.wav"), sig, SR, subtype="PCM_16")

    dur = 1.2
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    roar = np.convolve(np.random.randn(len(t)), np.ones(60) / 60.0, mode="same") * np.sin(np.pi * t / dur)
    crackle = (np.random.rand(len(t)) > 0.992).astype(float) * np.random.randn(len(t)) * 0.6
    sig = roar * 0.8 + crackle * 0.35
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.65
    sf.write(str(SFX_DIR / "fire_whoosh.wav"), sig, SR, subtype="PCM_16")

    dur = 1.4
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    bell = (
        0.55 * np.sin(2 * np.pi * 528 * t) * np.exp(-t * 2.8)
        + 0.30 * np.sin(2 * np.pi * 792 * t) * np.exp(-t * 3.5)
        + 0.15 * np.sin(2 * np.pi * 1056 * t) * np.exp(-t * 4.5)
    ) * np.minimum(1.0, t / 0.015)
    sig = bell / (np.max(np.abs(bell)) + 1e-6) * 0.55
    sf.write(str(SFX_DIR / "glow_chime.wav"), sig, SR, subtype="PCM_16")


def generate_bgm(total_duration: float):
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    dur = total_duration + 2.0
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)

    drone = (
        0.38 * np.sin(2 * np.pi * 73.42 * t)
        + 0.24 * np.sin(2 * np.pi * 110.0 * t)
        + 0.18 * np.sin(2 * np.pi * 146.83 * t)
        + 0.08 * np.sin(2 * np.pi * 220.0 * t)
    ) * (0.78 + 0.22 * np.sin(2 * np.pi * 0.12 * t))

    beat_t = np.mod(t, 1.2)
    dhol_pulse = np.sin(2 * np.pi * (82 * np.exp(-beat_t * 10) + 48) * beat_t) * np.exp(-beat_t * 6.5) * 0.28

    mix = drone * 0.45 + dhol_pulse
    fade_in = np.minimum(1.0, t / 0.8)
    fade_out = np.minimum(1.0, np.maximum(0.0, (dur - t) / 1.5))
    mix = mix * fade_in * fade_out
    mix = mix / (np.max(np.abs(mix)) + 1e-6) * 0.45

    bgm_wav = MUSIC_DIR / "epic_ambient_dhol.wav"
    sf.write(str(bgm_wav), mix, SR, subtype="PCM_16")
    return bgm_wav


def main():
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing! Please set GEMINI_API_KEY in environment or C:\\YT_Project\\YT_3\\YT_3\\gemini-hindi-tts-studio\\.env"
        )

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    fps = manifest.get("fps", 30)
    scenes = manifest["scenes"]
    client = genai.Client(api_key=api_key, http_options={"api_version": "v1alpha"})

    # Optional faster-whisper alignment
    whisper_model = None
    try:
        from faster_whisper import WhisperModel
        whisper_model = WhisperModel("small", device="cpu", compute_type="int8")
    except Exception:
        whisper_model = None

    print(f"Generating Hindi TTS via {MODEL_ID} for {len(scenes)} scenes...")
    for idx, scene in enumerate(scenes):
        sid = scene["id"]
        phase = scene.get("phase", "story")
        speed = 1.04 if phase == "hook" else 0.96 if phase in ("climax", "purana_check") else 0.98
        style = "epic_dramatic" if phase in ("hook", "climax") else "mythology_cinematic"

        mp3_path = AUDIO_DIR / f"{sid}.mp3"
        raw_wav = AUDIO_DIR / f"{sid}_raw.wav"
        final_wav = AUDIO_DIR / f"{sid}.wav"

        if not (mp3_path.exists() and mp3_path.stat().st_size > 5000):
            if idx > 0:
                time.sleep(20.5)
            synthesize_chunk_to_mp3(
                client=client,
                chunk_text=scene["narration"],
                out_mp3_path=mp3_path,
                voice_name="Algenib",
                style_key=style,
                speed=speed,
                language_code="hi-IN",
            )
        else:
            print(f"  {sid}: reusing cached {mp3_path.name}")

        seg = AudioSegment.from_mp3(str(mp3_path)).set_frame_rate(SR).set_channels(1)
        seg.export(str(raw_wav), format="wav")
        if phase == "hook" and (len(seg) / 1000.0) > 3.4:
            fast_wav = AUDIO_DIR / f"{sid}_fast.wav"
            subprocess.run(
                [os.path.join(FFMPEG_BIN, "ffmpeg.exe"), "-y", "-i", str(raw_wav), "-af", "atempo=1.35", str(fast_wav)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            fast_wav.replace(raw_wav)
        samples, _ = sf.read(str(raw_wav), dtype="float64")
        trimmed, _ = trim_silence(samples, SR, top_db=40.0, pad_start=0.02 if idx == 0 else 0.06, pad_end=0.08)
        sf.write(str(raw_wav), trimmed, SR, subtype="PCM_16")
        audio_dur = normalize_wav(raw_wav, final_wav, target_lufs=-16.0)
        if raw_wav.exists():
            raw_wav.unlink()

        w_words = None
        if whisper_model is not None:
            try:
                w_seg = AudioSegment.from_wav(str(final_wav)).set_frame_rate(16000).set_channels(1)
                audio_16k = np.array(w_seg.get_array_of_samples(), dtype=np.float32) / 32768.0
                segs, _ = whisper_model.transcribe(audio_16k, language="hi", word_timestamps=True)
                w_words = []
                for s in segs:
                    if s.words:
                        for wd in s.words:
                            w_words.append({"start": wd.start, "end": wd.end, "word": wd.word})
            except Exception:
                w_words = None

        word_timings = align_words_proportional(scene["narration"], audio_dur, w_words)
        pad = 0.25 if phase == "hook" else 0.42
        frames = max(30, round((audio_dur + pad) * fps))
        scene_dur = round(frames / fps, 4)

        scene["audio_file"] = f"audio/{sid}.wav"
        scene["audio_duration"] = round(audio_dur, 4)
        scene["duration"] = scene_dur
        scene["duration_frames"] = frames
        scene["word_timings"] = word_timings
        scene["status"] = "audio_ready"
        print(f"  {sid}: audio={audio_dur:.2f}s -> scene={scene_dur:.2f}s ({frames}f)")

    total_dur = sum(s["duration"] for s in scenes)
    total_frames = sum(s["duration_frames"] for s in scenes)
    manifest["total_duration"] = round(total_dur, 3)
    manifest["total_frames"] = total_frames

    generate_sfx()
    bgm_wav = generate_bgm(total_dur)

    master_voice = np.zeros(int(np.ceil(total_dur * SR)) + SR, dtype=np.float64)
    master_sfx = np.zeros_like(master_voice)
    voice_env = np.zeros_like(master_voice)

    cur_frame = 0
    srt_subs = []
    for scene in scenes:
        start_sec = cur_frame / fps
        start_sample = int(round(start_sec * SR))
        v_data, _ = sf.read(str(PROJECT_DIR / scene["audio_file"]), dtype="float64")
        end_sample = min(len(master_voice), start_sample + len(v_data))
        master_voice[start_sample:end_sample] += v_data[: end_sample - start_sample]
        voice_env[start_sample:end_sample] = 1.0

        sfx_name = scene.get("sfx", "none")
        if sfx_name and sfx_name != "none":
            sfx_path = SFX_DIR / f"{sfx_name}.wav"
            if sfx_path.exists():
                sx, _ = sf.read(str(sfx_path), dtype="float64")
                s_end = min(len(master_sfx), start_sample + len(sx))
                master_sfx[start_sample:s_end] += sx[: s_end - start_sample] * 0.42

        wt = scene["word_timings"]
        for c in range(0, len(wt), 4):
            grp = wt[c : c + 4]
            if not grp:
                continue
            sub_start = start_sec + grp[0]["start"]
            sub_end = max(sub_start + 0.2, start_sec + grp[-1]["end"])
            srt_subs.append(
                srt.Subtitle(
                    index=len(srt_subs) + 1,
                    start=timedelta(seconds=sub_start),
                    end=timedelta(seconds=sub_end),
                    content=" ".join(g["word"] for g in grp),
                )
            )
        cur_frame += scene["duration_frames"]

    exact_samples = int(round((total_frames / fps) * SR))
    master_voice = master_voice[:exact_samples]
    master_sfx = master_sfx[:exact_samples]
    voice_env = voice_env[:exact_samples]

    win = int(0.25 * SR)
    cs = np.cumsum(np.insert(voice_env, 0, 0.0))
    half = win // 2
    idx_hi = np.minimum(len(voice_env), np.arange(len(voice_env)) + half + 1)
    idx_lo = np.maximum(0, np.arange(len(voice_env)) - half)
    smooth_env = (cs[idx_hi] - cs[idx_lo]) / np.maximum(1, idx_hi - idx_lo)

    bgm_data, _ = sf.read(str(bgm_wav), dtype="float64")
    bgm_data = bgm_data[:exact_samples]
    master_mix = master_voice + bgm_data * (0.22 - 0.11 * smooth_env) + master_sfx

    raw_mix = AUDIO_DIR / "master_mix_raw.wav"
    final_mix = AUDIO_DIR / "master_mix.wav"
    sf.write(str(raw_mix), master_mix, SR, subtype="PCM_16")
    normalize_wav(raw_mix, final_mix, target_lufs=-16.0)
    if raw_mix.exists():
        raw_mix.unlink()

    rem_audio = PROJECT_DIR / "remotion" / "public" / "audio"
    rem_audio.mkdir(parents=True, exist_ok=True)
    sf.write(str(rem_audio / "master_mix.wav"), *sf.read(str(final_mix), dtype="int16"), subtype="PCM_16")

    with open(OUTPUT_DIR / "subtitles.srt", "w", encoding="utf-8") as f:
        f.write(srt.compose(srt_subs))

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print("Bhasmasur audio & manifest complete!")


if __name__ == "__main__":
    main()
