import io
import os
import re
import subprocess
import time
import wave
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(Path(__file__).resolve().parent / ".env")

MODEL_ID = "gemini-3.1-flash-tts-preview"

# Configure FFmpeg path on Windows BEFORE importing pydub
DEFAULT_WINGET_FFMPEG = str(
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
FFMPEG_BIN_DIR = os.getenv("FFMPEG_BIN_DIR", "").strip()
if FFMPEG_BIN_DIR and Path(FFMPEG_BIN_DIR).exists():
    os.environ["PATH"] = FFMPEG_BIN_DIR + os.pathsep + os.environ.get("PATH", "")
elif Path(DEFAULT_WINGET_FFMPEG).exists():
    os.environ["PATH"] = DEFAULT_WINGET_FFMPEG + os.pathsep + os.environ.get("PATH", "")

from pydub import AudioSegment

AudioSegment.converter = "ffmpeg"
AudioSegment.ffprobe = "ffprobe"

DEFAULT_VOICE = "Algenib"
DEFAULT_LANGUAGE_CODE = "hi-IN"

PREBUILT_VOICES: List[Dict[str, str]] = [
    {"name": "Algenib", "gender": "Male", "tone": "Gravelly, Deep & Dramatic (Default)"},
    {"name": "Alnilam", "gender": "Male", "tone": "Firm, Deep & Commanding"},
    {"name": "Orus", "gender": "Male", "tone": "Firm & Authoritative"},
    {"name": "Charon", "gender": "Male", "tone": "Informative & Resonant"},
    {"name": "Sadaltager", "gender": "Male", "tone": "Knowledgeable Storyteller"},
    {"name": "Iapetus", "gender": "Male", "tone": "Clear & Steady"},
    {"name": "Algieba", "gender": "Male", "tone": "Smooth Narrator"},
    {"name": "Rasalgethi", "gender": "Male", "tone": "Documentary / Narrative"},
    {"name": "Kore", "gender": "Female", "tone": "Firm & Clear"},
    {"name": "Sulafat", "gender": "Female", "tone": "Warm Storyteller"},
]

STYLE_PRESETS: Dict[str, str] = {
    "mythology_cinematic": (
        "Deep, powerful Indian male narration with a mature storyteller character "
        "(35-40 years). Clear, fluent Hindi pronunciation and accurate Sanskrit "
        "pronunciation. Cinematic emotional expressions, natural pauses and dramatic "
        "emphasis, delivered in a devotional mythology storytelling style."
    ),
    "epic_dramatic": (
        "Deep, intense Indian male narration (mature storyteller, 35-40 years). "
        "High-stakes devotional mythology storytelling with dramatic emphasis, "
        "cinematic emotional expressions, natural pauses, and crisp Hindi/Sanskrit pronunciation."
    ),
    "calm_devotional": (
        "Warm, deep, reverent Indian male narration (35-40 years). Devotional "
        "Purana katha storytelling delivery with gentle cadence, natural pauses, "
        "and accurate Hindi and Sanskrit pronunciation."
    ),
    "documentary_neutral": (
        "Clear, deep, authoritative Indian male narrator (35-40 years). Balanced, "
        "fluent Hindi and Sanskrit diction with measured natural pauses."
    ),
}


def get_api_key() -> str:
    return (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()


def split_hindi_script_into_chunks(script: str, max_chars: int = 480) -> List[str]:
    """
    Split a Hindi/Sanskrit script into chunks at sentence boundaries
    (purna viram '।', '.', '?', '!', or line breaks) without cutting mid-sentence.
    """
    cleaned = re.sub(r"\r\n?", "\n", script).strip()
    if not cleaned:
        return []

    # Split into paragraphs first, then sentences keeping delimiters
    paragraphs = [p.strip() for p in cleaned.split("\n") if p.strip()]
    sentences: List[str] = []
    for para in paragraphs:
        parts = re.split(r"(?<=[।\.\?\!])\s+", para)
        for p in parts:
            p = p.strip()
            if p:
                sentences.append(p)

    chunks: List[str] = []
    current = ""
    for sent in sentences:
        # If a single sentence exceeds max_chars, split softly at commas/semicolons
        if len(sent) > max_chars:
            if current:
                chunks.append(current.strip())
                current = ""
            sub_parts = re.split(r"(?<=[,;—–])\s+", sent)
            sub_buf = ""
            for sp in sub_parts:
                if len(sub_buf) + len(sp) + 1 <= max_chars:
                    sub_buf = f"{sub_buf} {sp}".strip()
                else:
                    if sub_buf:
                        chunks.append(sub_buf.strip())
                    sub_buf = sp
            if sub_buf:
                chunks.append(sub_buf.strip())
            continue

        if not current:
            current = sent
        elif len(current) + len(sent) + 1 <= max_chars:
            current = f"{current} {sent}"
        else:
            chunks.append(current.strip())
            current = sent

    if current:
        chunks.append(current.strip())

    return chunks


def _extract_sample_rate(mime_type: Optional[str], default_rate: int = 24000) -> int:
    if not mime_type:
        return default_rate
    m = re.search(r"rate=(\d+)", mime_type)
    if m:
        return int(m.group(1))
    return default_rate


def _pcm_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = 24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit PCM
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


def _build_tts_prompt(chunk_text: str, style_desc: str, speed: float) -> str:
    pace_note = "natural measured pace"
    if speed < 0.92:
        pace_note = "slow, deliberate, dramatic pace"
    elif speed > 1.08:
        pace_note = "energetic, brisk narrative pace"

    return (
        f"[Language: hi-IN. Narration direction: {style_desc} Speak at a {pace_note}. "
        "Maintain a deep, powerful Indian male mature storyteller character (35-40 years), "
        "clear fluent Hindi pronunciation, accurate Sanskrit pronunciation (halant, anusvara, visarga), "
        "cinematic emotional expressions, devotional mythology storytelling delivery, "
        "and natural pauses with dramatic emphasis at punctuation.]\n\n"
        f"{chunk_text}"
    )


def synthesize_chunk_to_mp3(
    client: genai.Client,
    chunk_text: str,
    out_mp3_path: Path,
    voice_name: str = DEFAULT_VOICE,
    style_key: str = "mythology_cinematic",
    custom_style: str = "",
    speed: float = 1.0,
    language_code: str = DEFAULT_LANGUAGE_CODE,
) -> Tuple[Path, float]:
    """
    Call official Gemini 3.1 Flash TTS Preview API, collect raw audio bytes,
    convert to MP3 (applying exact FFmpeg atempo if speed != 1.0), and return (path, duration_sec).
    """
    style_desc = custom_style.strip() or STYLE_PRESETS.get(
        style_key, STYLE_PRESETS["mythology_cinematic"]
    )
    prompt = _build_tts_prompt(chunk_text, style_desc, speed)

    config = types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            language_code=language_code,
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                    voice_name=voice_name
                )
            ),
        ),
    )

    raw_bytes = b""
    mime_type: Optional[str] = None
    last_err = None

    for attempt in range(6):
        try:
            cur_prompt = prompt if attempt == 0 else f"Read aloud clearly in Hindi:\n\n{chunk_text}"
            response = client.models.generate_content(
                model=MODEL_ID,
                contents=cur_prompt,
                config=config,
            )
            audio_chunks: List[bytes] = []
            mime_type = None
            if response.candidates:
                for candidate in response.candidates:
                    if candidate.content and candidate.content.parts:
                        for part in candidate.content.parts:
                            if part.inline_data and part.inline_data.data:
                                audio_chunks.append(part.inline_data.data)
                                if part.inline_data.mime_type:
                                    mime_type = part.inline_data.mime_type
            raw_bytes = b"".join(audio_chunks)
            if raw_bytes:
                break
            last_err = RuntimeError("Gemini TTS API returned empty audio data.")
            if attempt < 5:
                time.sleep(20.5)
                continue
        except Exception as exc:
            last_err = exc
            err_str = str(exc)
            if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                if "PerDay" in err_str or "per day" in err_str.lower():
                    raise RuntimeError(
                        "Gemini TTS daily quota (Free Tier: 10 requests/day) exceeded. "
                        "Wait for quota reset or upgrade billing in Google AI Studio."
                    ) from exc
                m = re.search(r"retry in (\d+(?:\.\d+)?)s", err_str, re.IGNORECASE)
                wait_s = float(m.group(1)) + 2.0 if m else 22.0
                if wait_s > 120.0:
                    raise RuntimeError(
                        f"Gemini TTS rate limit exceeded (retry delay {wait_s:.0f}s)."
                    ) from exc
                wait_s = max(wait_s, 18.0)
                if attempt < 5:
                    time.sleep(wait_s)
                    continue
            raise

    if not raw_bytes:
        raise RuntimeError(f"Gemini TTS failed after retries: {last_err}")

    tmp_wav = out_mp3_path.with_suffix(".tmp.wav")
    if mime_type and ("wav" in mime_type.lower() or raw_bytes[:4] == b"RIFF"):
        tmp_wav.write_bytes(raw_bytes)
    elif mime_type and "mp3" in mime_type.lower():
        seg = AudioSegment.from_file(io.BytesIO(raw_bytes), format="mp3")
        seg.export(str(tmp_wav), format="wav")
    else:
        sample_rate = _extract_sample_rate(mime_type, default_rate=24000)
        wav_bytes = _pcm_to_wav_bytes(raw_bytes, sample_rate=sample_rate)
        tmp_wav.write_bytes(wav_bytes)

    # Encode to clean 192kbps MP3, with atempo speed adjustment if requested
    clamped_speed = max(0.5, min(2.0, float(speed)))
    af_filters = ["highpass=f=70"]
    if abs(clamped_speed - 1.0) > 0.02:
        af_filters.append(f"atempo={clamped_speed:.2f}")
    af_filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(tmp_wav),
        "-af",
        ",".join(af_filters),
        "-ar",
        "44100",
        "-ac",
        "1",
        "-b:a",
        "192k",
        str(out_mp3_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if tmp_wav.exists():
        tmp_wav.unlink()

    seg = AudioSegment.from_mp3(str(out_mp3_path))
    return out_mp3_path, round(len(seg) / 1000.0, 2)


def merge_mp3_chunks(
    chunk_paths: List[Path],
    output_mp3_path: Path,
    pause_ms: int = 350,
) -> float:
    """
    Merge all chunk MP3 files in exact order with a natural inter-chunk pause.
    Returns total duration in seconds.
    """
    if not chunk_paths:
        raise ValueError("No audio chunks to merge.")

    silence = AudioSegment.silent(duration=max(0, pause_ms), frame_rate=44100)
    combined = AudioSegment.empty()
    for idx, p in enumerate(chunk_paths):
        seg = AudioSegment.from_mp3(str(p))
        if idx > 0 and pause_ms > 0:
            combined += silence
        combined += seg

    combined.export(str(output_mp3_path), format="mp3", bitrate="192k")
    return round(len(combined) / 1000.0, 2)


def generate_full_voiceover(
    script: str,
    job_dir: Path,
    voice_name: str = DEFAULT_VOICE,
    style_key: str = "mythology_cinematic",
    custom_style: str = "",
    speed: float = 1.0,
    max_chars: int = 480,
    pause_ms: int = 350,
    on_progress: Optional[Callable[[Dict], None]] = None,
) -> Dict:
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not configured in environment variables or .env file."
        )

    chunks = split_hindi_script_into_chunks(script, max_chars=max_chars)
    if not chunks:
        raise ValueError("Script is empty after trimming whitespace.")

    job_dir.mkdir(parents=True, exist_ok=True)
    client = genai.Client(api_key=api_key, http_options={"api_version": "v1alpha"})

    chunk_results = []
    chunk_paths: List[Path] = []
    total = len(chunks)

    for i, text in enumerate(chunks, start=1):
        if on_progress:
            on_progress({
                "status": "generating",
                "current": i,
                "total": total,
                "message": f"Generating chunk {i}/{total}...",
            })
        out_file = job_dir / f"chunk_{i:03d}.mp3"
        _, dur = synthesize_chunk_to_mp3(
            client=client,
            chunk_text=text,
            out_mp3_path=out_file,
            voice_name=voice_name,
            style_key=style_key,
            custom_style=custom_style,
            speed=speed,
        )
        chunk_paths.append(out_file)
        chunk_results.append({
            "index": i,
            "filename": out_file.name,
            "text": text,
            "duration_sec": dur,
        })

    if on_progress:
        on_progress({
            "status": "merging",
            "current": total,
            "total": total,
            "message": "Merging all MP3 chunks into complete voiceover...",
        })

    merged_path = job_dir / "complete_voiceover.mp3"
    total_dur = merge_mp3_chunks(chunk_paths, merged_path, pause_ms=pause_ms)

    return {
        "model": MODEL_ID,
        "voice": voice_name,
        "style": style_key,
        "speed": speed,
        "chunk_count": total,
        "total_duration_sec": total_dur,
        "chunks": chunk_results,
        "merged_filename": merged_path.name,
    }
