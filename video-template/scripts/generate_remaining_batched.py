import io
import json
import os
import re
import subprocess
import sys
import time
import wave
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

TTS_STUDIO_DIR = Path(r"C:\YT_Project\YT_3\YT_3\gemini-hindi-tts-studio")
sys.path.insert(0, str(TTS_STUDIO_DIR))

from dotenv import load_dotenv
load_dotenv(TTS_STUDIO_DIR / ".env")

import numpy as np
import soundfile as sf
from google import genai
from google.genai import types
from pydub import AudioSegment
from faster_whisper import WhisperModel

from tts_engine import get_api_key, _extract_sample_rate, _pcm_to_wav_bytes

AudioSegment.converter = os.path.join(FFMPEG_BIN, "ffmpeg.exe")
AudioSegment.ffprobe = os.path.join(FFMPEG_BIN, "ffprobe.exe")

PROJECT_DIR = Path(r"C:\YT_Project\YT_3\YT_3\projects\bhasmasur-aur-mohini")
MANIFEST_PATH = PROJECT_DIR / "manifest.json"
AUDIO_DIR = PROJECT_DIR / "audio"

MODELS_TO_TRY = [
    "gemini-2.5-flash-preview-tts",
    "gemini-3.8-flash-tts",
    "gemini-3.8-flash-lite-tts",
]


def call_gemini_batch(client: genai.Client, batch_scenes: list, batch_name: str) -> Path:
    joined = "\n\n... \n\n".join(s["narration"] for s in batch_scenes)
    prompt = (
        "[Language: hi-IN. Narration direction: Deep, powerful Indian male narration "
        "with a mature storyteller character (35-40 years). Clear, fluent Hindi pronunciation "
        "and accurate Sanskrit pronunciation. Cinematic emotional expressions, natural pauses "
        "and dramatic emphasis, devotional mythology storytelling delivery. "
        "Pause noticeably at each '...' separator.]\n\n"
        + joined
    )

    config = types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            language_code="hi-IN",
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Algenib")
            ),
        ),
    )

    last_err = None
    for model_id in MODELS_TO_TRY:
        print(f"[{batch_name}] Trying {model_id} for {len(batch_scenes)} scenes...")
        try:
            resp = client.models.generate_content(
                model=model_id,
                contents=prompt,
                config=config,
            )
            chunks = []
            mime = None
            if resp.candidates:
                for cand in resp.candidates:
                    if cand.content and cand.content.parts:
                        for part in cand.content.parts:
                            if part.inline_data and part.inline_data.data:
                                chunks.append(part.inline_data.data)
                                if part.inline_data.mime_type:
                                    mime = part.inline_data.mime_type
            raw = b"".join(chunks)
            if not raw:
                last_err = RuntimeError(f"{model_id} returned empty audio")
                continue

            out_wav = AUDIO_DIR / f"{batch_name}.wav"
            if mime and ("wav" in mime.lower() or raw[:4] == b"RIFF"):
                out_wav.write_bytes(raw)
            else:
                sr = _extract_sample_rate(mime, 24000)
                out_wav.write_bytes(_pcm_to_wav_bytes(raw, sr))
            print(f"[{batch_name}] Success with {model_id}: {out_wav.name} ({out_wav.stat().st_size} bytes)")
            return out_wav
        except Exception as exc:
            print(f"[{batch_name}] {model_id} failed: {exc}")
            last_err = exc
            time.sleep(2)

    raise RuntimeError(f"All Gemini TTS models failed for {batch_name}: {last_err}")


def split_batch_into_scenes(batch_wav: Path, batch_scenes: list, whisper: WhisperModel):
    seg = AudioSegment.from_wav(str(batch_wav)).set_frame_rate(44100).set_channels(1)
    samples = np.array(seg.get_array_of_samples(), dtype=np.float64) / 32768.0
    sr = 44100
    total_dur = len(samples) / sr

    # Extract all Whisper word timestamps using 16kHz float32 numpy array (avoids PyAV metadata_errors bug)
    audio_16k = np.array(seg.set_frame_rate(16000).get_array_of_samples(), dtype=np.float32) / 32768.0
    segs, _ = whisper.transcribe(audio_16k, language="hi", word_timestamps=True)
    w_words = []
    for s in segs:
        if s.words:
            for wd in s.words:
                w_words.append({"start": float(wd.start), "end": float(wd.end), "word": wd.word})

    # Compute cumulative word counts per scene to map target split points
    scene_word_counts = [len(s["narration"].split()) for s in batch_scenes]
    total_script_words = sum(scene_word_counts)

    # Find local silence valleys (20ms RMS)
    win = int(0.02 * sr)
    n_frames = len(samples) // win
    rms = np.sqrt(np.mean(samples[: n_frames * win].reshape(n_frames, win) ** 2, axis=1) + 1e-12)

    boundaries = [0.0]
    cum_words = 0
    for i in range(len(batch_scenes) - 1):
        cum_words += scene_word_counts[i]
        frac = cum_words / total_script_words
        if len(w_words) >= total_script_words * 0.55:
            wi = min(len(w_words) - 2, max(0, int(round(frac * len(w_words))) - 1))
            est_t = 0.5 * (w_words[wi]["end"] + w_words[wi + 1]["start"])
        else:
            est_t = frac * total_dur

        # Snap to quietest 20ms valley within +/- 1.1s of est_t (strictly after previous boundary + 1.5s)
        lo_t = max(boundaries[-1] + 1.5, est_t - 1.1)
        hi_t = min(total_dur - 1.5, est_t + 1.1)
        lo_idx = max(0, int(lo_t / 0.02))
        hi_idx = min(len(rms) - 1, int(hi_t / 0.02))
        if hi_idx > lo_idx:
            best_idx = lo_idx + int(np.argmin(rms[lo_idx : hi_idx + 1]))
            split_t = best_idx * 0.02
        else:
            split_t = est_t
        boundaries.append(split_t)
    boundaries.append(total_dur)

    for idx, scene in enumerate(batch_scenes):
        st_ms = int(boundaries[idx] * 1000)
        en_ms = int(boundaries[idx + 1] * 1000)
        clip = seg[st_ms:en_ms]
        out_mp3 = AUDIO_DIR / f"{scene['id']}.mp3"
        clip.export(str(out_mp3), format="mp3", bitrate="192k")
        print(f"  Split {scene['id']}: {boundaries[idx]:.2f}s -> {boundaries[idx+1]:.2f}s ({len(clip)/1000.0:.2f}s)")


def main():
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing")

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    missing = [
        s for s in manifest["scenes"]
        if not ((AUDIO_DIR / f"{s['id']}.mp3").exists() and (AUDIO_DIR / f"{s['id']}.mp3").stat().st_size > 5000)
    ]
    print(f"Missing scenes: {[s['id'] for s in missing]}")
    if not missing:
        print("All scenes already cached!")
        return

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1alpha"})
    whisper = WhisperModel("small", device="cpu", compute_type="int8")

    # Split missing into 2 batches (~10 scenes each)
    mid = (len(missing) + 1) // 2
    batches = [("batch_a", missing[:mid]), ("batch_b", missing[mid:])]

    for bname, bscenes in batches:
        if not bscenes:
            continue
        cached_wav = AUDIO_DIR / f"{bname}.wav"
        if cached_wav.exists() and cached_wav.stat().st_size > 10000:
            print(f"[{bname}] Reusing cached {cached_wav.name}")
            bwav = cached_wav
        else:
            bwav = call_gemini_batch(client, bscenes, bname)
            time.sleep(2)
        split_batch_into_scenes(bwav, bscenes, whisper)

    print("Batched generation and splitting complete!")


if __name__ == "__main__":
    main()
