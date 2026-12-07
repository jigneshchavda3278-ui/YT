import asyncio
import json
import os
import re
import subprocess
import sys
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

import edge_tts
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
import srt
from datetime import timedelta
from pydub import AudioSegment

AudioSegment.converter = os.path.join(FFMPEG_BIN, "ffmpeg.exe")
AudioSegment.ffprobe = os.path.join(FFMPEG_BIN, "ffprobe.exe")

PROJECT_DIR = Path(r"C:\YT_Project\YT_3\YT_3\projects\hanuman-vs-bali")
MANIFEST_PATH = PROJECT_DIR / "manifest.json"
AUDIO_DIR = PROJECT_DIR / "audio"
SFX_DIR = PROJECT_DIR / "assets" / "sfx"
MUSIC_DIR = PROJECT_DIR / "assets" / "music"
OUTPUT_DIR = PROJECT_DIR / "output"

SR = 44100


def trim_silence(samples: np.ndarray, sr: int, top_db: float = 42.0, pad_start: float = 0.04, pad_end: float = 0.08):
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
    trimmed_start_sec = start_idx / sr
    return samples[start_idx:end_idx], trimmed_start_sec


def apply_compressor_and_normalize(in_wav: Path, out_wav: Path, target_lufs: float = -16.0):
    # Gentle compression via ffmpeg acompressor, then pyloudnorm to -16 LUFS
    tmp_comp = in_wav.with_suffix(".comp.wav")
    cmd = [
        os.path.join(FFMPEG_BIN, "ffmpeg.exe"),
        "-y", "-i", str(in_wav),
        "-af", "highpass=f=75,acompressor=threshold=-20dB:ratio=2.5:attack=10:release=120:makeup=2dB",
        "-ar", str(SR), "-ac", "1",
        str(tmp_comp)
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    data, rate = sf.read(str(tmp_comp), dtype="float64")
    meter = pyln.Meter(rate)
    loudness = meter.integrated_loudness(data)
    if np.isfinite(loudness):
        normalized = pyln.normalize.loudness(data, loudness, target_lufs)
    else:
        normalized = data
    # Soft clip / peak limit at -1.0 dBFS
    peak = np.max(np.abs(normalized))
    if peak > 0.89:
        normalized = normalized * (0.89 / peak)
    sf.write(str(out_wav), normalized, rate, subtype="PCM_16")
    if tmp_comp.exists():
        tmp_comp.unlink()
    return len(normalized) / rate


def align_words_to_script(script_text: str, boundary_events: list, total_audio_dur: float, trim_offset: float):
    # Split script into display words keeping punctuation attached for display
    raw_words = script_text.strip().split()
    if not raw_words:
        return []

    if boundary_events and len(boundary_events) > 0:
        # Match boundary events sequentially to script words
        timings = []
        ev_idx = 0
        for w in raw_words:
            clean_w = re.sub(r"[।,\.\?\!\-]", "", w)
            if ev_idx < len(boundary_events):
                ev = boundary_events[ev_idx]
                st = max(0.0, ev["start"] - trim_offset)
                en = max(st + 0.08, ev["end"] - trim_offset)
                ev_idx += 1
                # If script word was hyphenated like वायु-पुत्र, consume next boundary if matched
                if "-" in clean_w and ev_idx < len(boundary_events):
                    ev2 = boundary_events[ev_idx]
                    en = max(en, ev2["end"] - trim_offset)
                    ev_idx += 1
                timings.append({"word": w, "start": round(st, 3), "end": round(min(total_audio_dur, en), 3)})
            else:
                prev_end = timings[-1]["end"] if timings else 0.0
                timings.append({"word": w, "start": round(prev_end, 3), "end": round(total_audio_dur, 3)})
        # Ensure monotonic & cover cleanly
        for i in range(len(timings)):
            if i > 0 and timings[i]["start"] < timings[i - 1]["end"]:
                timings[i]["start"] = timings[i - 1]["end"]
            if timings[i]["end"] <= timings[i]["start"]:
                timings[i]["end"] = round(min(total_audio_dur, timings[i]["start"] + 0.12), 3)
        return timings

    # Fallback: proportional character length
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


async def synth_scene(scene: dict, idx: int):
    scene_id = scene["id"]
    text = scene["narration"]
    phase = scene.get("phase", "story")

    if phase == "hook":
        rate = "+4%"
        pitch = "+0Hz"
    elif phase in ("why_no_fight", "myth_check"):
        rate = "-4%"
        pitch = "-2Hz"
    else:
        rate = "-2%"
        pitch = "-1Hz"

    raw_mp3 = AUDIO_DIR / f"{scene_id}_raw.mp3"
    raw_wav = AUDIO_DIR / f"{scene_id}_raw.wav"
    final_wav = AUDIO_DIR / f"{scene_id}.wav"

    communicate = edge_tts.Communicate(text, voice="hi-IN-MadhurNeural", rate=rate, pitch=pitch, boundary="WordBoundary")
    boundaries = []
    with open(raw_mp3, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                boundaries.append({
                    "text": chunk["text"],
                    "start": start_s,
                    "end": start_s + dur_s,
                })

    # Convert mp3 to wav
    seg = AudioSegment.from_mp3(str(raw_mp3)).set_frame_rate(SR).set_channels(1)
    seg.export(str(raw_wav), format="wav")

    # Trim silence (hook scene 1 starts immediately at ~0.02s!)
    samples, _ = sf.read(str(raw_wav), dtype="float64")
    pad_s = 0.02 if idx == 0 else 0.06
    pad_e = 0.08
    trimmed, trim_offset = trim_silence(samples, SR, top_db=40.0, pad_start=pad_s, pad_end=pad_e)
    sf.write(str(raw_wav), trimmed, SR, subtype="PCM_16")

    audio_dur = apply_compressor_and_normalize(raw_wav, final_wav, target_lufs=-16.0)
    word_timings = align_words_to_script(text, boundaries, audio_dur, trim_offset)

    # Cleanup raw files
    if raw_mp3.exists():
        raw_mp3.unlink()
    if raw_wav.exists():
        raw_wav.unlink()

    return audio_dur, word_timings


def generate_sfx():
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    # 1. dhol_impact.wav (deep war drum hit + sub boom)
    dur = 1.1
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    freq_env = 115 * np.exp(-t * 14) + 46
    phase = 2 * np.pi * np.cumsum(freq_env) / SR
    drum = np.sin(phase) * np.exp(-t * 4.5)
    snap = np.random.randn(len(t)) * np.exp(-t * 35) * 0.25
    sig = (drum * 0.85 + snap)
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.85
    sf.write(str(SFX_DIR / "dhol_impact.wav"), sig, SR, subtype="PCM_16")

    # 2. whoosh.wav (filtered wind sweep)
    dur = 0.75
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    noise = np.random.randn(len(t))
    # Simple moving average lowpass modulated by envelope
    env = np.sin(np.pi * t / dur) ** 1.6
    kernel = np.ones(45) / 45.0
    low = np.convolve(noise, kernel, mode="same")
    sig = low * env
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.55
    sf.write(str(SFX_DIR / "whoosh.wav"), sig, SR, subtype="PCM_16")

    # 3. fire_whoosh.wav (crackle + deep roar)
    dur = 1.2
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    noise = np.random.randn(len(t))
    kernel = np.ones(60) / 60.0
    roar = np.convolve(noise, kernel, mode="same") * np.sin(np.pi * t / dur)
    crackle = (np.random.rand(len(t)) > 0.992).astype(float) * np.random.randn(len(t)) * 0.6
    sig = roar * 0.8 + crackle * 0.35
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.65
    sf.write(str(SFX_DIR / "fire_whoosh.wav"), sig, SR, subtype="PCM_16")

    # 4. glow_chime.wav (warm temple bell / celestial shimmer)
    dur = 1.4
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    bell = (
        0.55 * np.sin(2 * np.pi * 528 * t) * np.exp(-t * 2.8)
        + 0.30 * np.sin(2 * np.pi * 792 * t) * np.exp(-t * 3.5)
        + 0.15 * np.sin(2 * np.pi * 1056 * t) * np.exp(-t * 4.5)
    )
    attack = np.minimum(1.0, t / 0.015)
    sig = bell * attack
    sig = sig / (np.max(np.abs(sig)) + 1e-6) * 0.55
    sf.write(str(SFX_DIR / "glow_chime.wav"), sig, SR, subtype="PCM_16")

    # 5. sword_clink.wav (metallic clash)
    dur = 0.6
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    clang = (
        0.4 * np.sin(2 * np.pi * 1420 * t)
        + 0.35 * np.sin(2 * np.pi * 2310 * t)
        + 0.25 * np.sin(2 * np.pi * 3650 * t)
    ) * np.exp(-t * 9.0)
    sig = clang / (np.max(np.abs(clang)) + 1e-6) * 0.55
    sf.write(str(SFX_DIR / "sword_clink.wav"), sig, SR, subtype="PCM_16")


def generate_bgm(total_duration: float):
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    dur = total_duration + 2.0
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)

    # Epic Indian ambient score: D minor / Bhairav-inspired tanpura drone + slow war dhol pulse + warm pad
    # Root D2 (73.42 Hz), Fifth A2 (110.0 Hz), D3 (146.83 Hz), F3 (174.61 Hz)
    drone = (
        0.38 * np.sin(2 * np.pi * 73.42 * t)
        + 0.24 * np.sin(2 * np.pi * 110.0 * t)
        + 0.18 * np.sin(2 * np.pi * 146.83 * t)
        + 0.08 * np.sin(2 * np.pi * 220.0 * t)
    )
    # Slow breathing LFO
    lfo = 0.78 + 0.22 * np.sin(2 * np.pi * 0.12 * t)
    pad = drone * lfo

    # Soft epic dhol pulse every 1.2s
    beat_period = 1.2
    beat_t = np.mod(t, beat_period)
    dhol_pulse = np.sin(2 * np.pi * (82 * np.exp(-beat_t * 10) + 48) * beat_t) * np.exp(-beat_t * 6.5) * 0.28

    # Subtle bansuri-like harmonic motif every 4.8s
    motif = np.zeros(n)
    notes = [(0.0, 293.66, 1.4), (1.5, 349.23, 1.2), (2.8, 329.63, 1.5)]
    bar_len = 6.0
    num_bars = int(dur // bar_len) + 1
    for b in range(num_bars):
        for offset, freq, ndur in notes:
            st = int((b * bar_len + offset) * SR)
            en = min(n, st + int(ndur * SR))
            if st < n and en > st:
                lt = np.linspace(0, (en - st) / SR, en - st, endpoint=False)
                env = np.sin(np.pi * lt / ((en - st) / SR)) ** 1.5
                vib = 1.0 + 0.004 * np.sin(2 * np.pi * 5.0 * lt)
                motif[st:en] += np.sin(2 * np.pi * freq * vib * lt) * env * 0.10

    mix = pad * 0.45 + dhol_pulse + motif
    # Smooth fade in/out
    fade_in = np.minimum(1.0, t / 0.8)
    fade_out = np.minimum(1.0, np.maximum(0.0, (dur - t) / 1.5))
    mix = mix * fade_in * fade_out
    mix = mix / (np.max(np.abs(mix)) + 1e-6) * 0.45

    bgm_wav = MUSIC_DIR / "epic_ambient_dhol.wav"
    sf.write(str(bgm_wav), mix, SR, subtype="PCM_16")
    return bgm_wav


async def main():
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    fps = manifest.get("fps", 30)
    scenes = manifest["scenes"]

    print(f"Generating TTS for {len(scenes)} scenes...")
    for idx, scene in enumerate(scenes):
        audio_dur, word_timings = await synth_scene(scene, idx)
        # Pad 0.35-0.45s after audio, quantized to exact frames
        pad = 0.25 if scene.get("phase") == "hook" else 0.42
        raw_scene_dur = audio_dur + pad
        frames = max(30, round(raw_scene_dur * fps))
        scene_dur = round(frames / fps, 4)

        scene["audio_file"] = f"audio/{scene['id']}.wav"
        scene["audio_duration"] = round(audio_dur, 4)
        scene["duration"] = scene_dur
        scene["duration_frames"] = frames
        scene["word_timings"] = word_timings
        scene["status"] = "audio_ready"
        print(f"  {scene['id']}: audio={audio_dur:.2f}s -> scene={scene_dur:.2f}s ({frames}f), words={len(word_timings)}")

    total_dur = sum(s["duration"] for s in scenes)
    total_frames = sum(s["duration_frames"] for s in scenes)
    manifest["total_duration"] = round(total_dur, 3)
    manifest["total_frames"] = total_frames
    print(f"Total video duration: {total_dur:.2f}s ({total_frames} frames)")

    print("Generating original SFX and BGM...")
    generate_sfx()
    bgm_wav = generate_bgm(total_dur)

    # Assemble master narration track & full audio mix (with ducking + SFX)
    master_voice = np.zeros(int(np.ceil(total_dur * SR)) + SR, dtype=np.float64)
    master_sfx = np.zeros_like(master_voice)
    voice_env = np.zeros_like(master_voice)

    cur_frame = 0
    srt_subs = []
    for s_idx, scene in enumerate(scenes):
        start_sec = cur_frame / fps
        start_sample = int(round(start_sec * SR))
        v_data, _ = sf.read(str(PROJECT_DIR / scene["audio_file"]), dtype="float64")
        end_sample = min(len(master_voice), start_sample + len(v_data))
        master_voice[start_sample:end_sample] += v_data[: end_sample - start_sample]
        # Mark voice presence for ducking
        voice_env[start_sample:end_sample] = 1.0

        sfx_name = scene.get("sfx", "none")
        if sfx_name and sfx_name != "none":
            sfx_path = SFX_DIR / f"{sfx_name}.wav"
            if sfx_path.exists():
                sx, _ = sf.read(str(sfx_path), dtype="float64")
                s_end = min(len(master_sfx), start_sample + len(sx))
                master_sfx[start_sample:s_end] += sx[: s_end - start_sample] * 0.42

        # Build SRT chunks (3-4 words each)
        wt = scene["word_timings"]
        chunk_size = 4
        for c in range(0, len(wt), chunk_size):
            grp = wt[c : c + chunk_size]
            if not grp:
                continue
            sub_start = start_sec + grp[0]["start"]
            sub_end = start_sec + grp[-1]["end"]
            if sub_end <= sub_start:
                sub_end = sub_start + 0.2
            srt_subs.append(
                srt.Subtitle(
                    index=len(srt_subs) + 1,
                    start=timedelta(seconds=sub_start),
                    end=timedelta(seconds=sub_end),
                    content=" ".join(g["word"] for g in grp),
                )
            )

        cur_frame += scene["duration_frames"]

    # Trim to exact total_frames length
    exact_samples = int(round((total_frames / fps) * SR))
    master_voice = master_voice[:exact_samples]
    master_sfx = master_sfx[:exact_samples]
    voice_env = voice_env[:exact_samples]

    # Smooth ducking envelope for BGM (-18 to -20 dB below voice) using O(N) cumsum box filter
    win = int(0.25 * SR)
    cs = np.cumsum(np.insert(voice_env, 0, 0.0))
    half = win // 2
    idx_hi = np.minimum(len(voice_env), np.arange(len(voice_env)) + half + 1)
    idx_lo = np.maximum(0, np.arange(len(voice_env)) - half)
    smooth_env = (cs[idx_hi] - cs[idx_lo]) / np.maximum(1, idx_hi - idx_lo)
    bgm_data, _ = sf.read(str(bgm_wav), dtype="float64")
    bgm_data = bgm_data[:exact_samples]
    # When voice is active, BGM gain ~0.12 (~-18.5 dB); in gaps ~0.24
    bgm_gain = 0.22 - 0.11 * smooth_env
    master_mix = master_voice + bgm_data * bgm_gain + master_sfx

    # Normalize final audio mix to -16 LUFS
    raw_mix_path = AUDIO_DIR / "master_mix_raw.wav"
    final_mix_path = AUDIO_DIR / "master_mix.wav"
    sf.write(str(raw_mix_path), master_mix, SR, subtype="PCM_16")
    apply_compressor_and_normalize(raw_mix_path, final_mix_path, target_lufs=-16.0)
    if raw_mix_path.exists():
        raw_mix_path.unlink()

    # Copy master_mix.wav into remotion/public/audio/master_mix.wav
    rem_audio_dir = PROJECT_DIR / "remotion" / "public" / "audio"
    rem_audio_dir.mkdir(parents=True, exist_ok=True)
    sf.write(str(rem_audio_dir / "master_mix.wav"), *sf.read(str(final_mix_path), dtype="int16"), subtype="PCM_16")

    # Also save SRT
    with open(OUTPUT_DIR / "subtitles.srt", "w", encoding="utf-8") as f:
        f.write(srt.compose(srt_subs))

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print("Saved master_mix.wav, subtitles.srt, and updated manifest.json!")


if __name__ == "__main__":
    asyncio.run(main())
