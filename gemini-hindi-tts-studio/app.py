import threading
import uuid
from pathlib import Path
from typing import Dict, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from tts_engine import (
    DEFAULT_LANGUAGE_CODE,
    DEFAULT_VOICE,
    MODEL_ID,
    PREBUILT_VOICES,
    STYLE_PRESETS,
    generate_full_voiceover,
    get_api_key,
    split_hindi_script_into_chunks,
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUTS_DIR = BASE_DIR / "outputs"
STATIC_DIR = BASE_DIR / "static"
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Hindi AI Voice Over Generator (Gemini 3.1 Flash TTS)")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

JOBS: Dict[str, Dict] = {}
JOBS_LOCK = threading.Lock()


@app.get("/", response_class=HTMLResponse)
def index():
    html_file = STATIC_DIR / "index.html"
    return HTMLResponse(html_file.read_text(encoding="utf-8"))


@app.get("/api/config")
def api_config():
    # Never return the API key itself — only whether it is configured on the server
    return {
        "api_key_configured": bool(get_api_key()),
        "model": MODEL_ID,
        "default_voice": DEFAULT_VOICE,
        "language_code": DEFAULT_LANGUAGE_CODE,
        "voices": PREBUILT_VOICES,
        "styles": [
            {"key": k, "label": k.replace("_", " ").title(), "description": v}
            for k, v in STYLE_PRESETS.items()
        ],
    }


@app.post("/api/preview-chunks")
def api_preview_chunks(
    script_text: str = Form(""),
    max_chars: int = Form(480),
):
    chunks = split_hindi_script_into_chunks(script_text, max_chars=max(120, min(1500, max_chars)))
    return {"chunk_count": len(chunks), "chunks": chunks}


@app.post("/api/generate")
async def api_generate(
    script_text: str = Form(""),
    script_file: Optional[UploadFile] = File(None),
    voice_name: str = Form(DEFAULT_VOICE),
    style_key: str = Form("mythology_cinematic"),
    custom_style: str = Form(""),
    speed: float = Form(1.0),
    max_chars: int = Form(480),
    pause_ms: int = Form(350),
):
    if not get_api_key():
        raise HTTPException(
            status_code=400,
            detail="GEMINI_API_KEY is not set on the server. Add it to .env or Windows environment variables and restart.",
        )

    final_text = script_text.strip()
    if script_file is not None and script_file.filename:
        if not script_file.filename.lower().endswith(".txt"):
            raise HTTPException(status_code=400, detail="Only .txt files are supported.")
        raw = await script_file.read()
        try:
            file_text = raw.decode("utf-8")
        except UnicodeDecodeError:
            file_text = raw.decode("utf-16", errors="replace")
        if file_text.strip():
            final_text = file_text.strip()

    if not final_text:
        raise HTTPException(status_code=400, detail="Please paste a Hindi script or upload a .txt file.")

    job_id = uuid.uuid4().hex[:12]
    job_dir = OUTPUTS_DIR / job_id

    with JOBS_LOCK:
        JOBS[job_id] = {
            "job_id": job_id,
            "status": "queued",
            "current": 0,
            "total": 0,
            "message": "Starting voiceover generation...",
            "error": None,
            "result": None,
        }

    def run_job():
        def on_progress(info: Dict):
            with JOBS_LOCK:
                if job_id in JOBS:
                    JOBS[job_id].update(info)

        try:
            res = generate_full_voiceover(
                script=final_text,
                job_dir=job_dir,
                voice_name=voice_name,
                style_key=style_key,
                custom_style=custom_style,
                speed=speed,
                max_chars=max(120, min(1500, max_chars)),
                pause_ms=max(0, min(2000, pause_ms)),
                on_progress=on_progress,
            )
            with JOBS_LOCK:
                JOBS[job_id].update({
                    "status": "completed",
                    "current": res["chunk_count"],
                    "total": res["chunk_count"],
                    "message": "Completed successfully!",
                    "result": res,
                })
        except Exception as exc:
            with JOBS_LOCK:
                JOBS[job_id].update({
                    "status": "failed",
                    "message": "Generation failed",
                    "error": str(exc),
                })

    t = threading.Thread(target=run_job, daemon=True)
    t.start()

    return JSONResponse({"job_id": job_id})


@app.get("/api/jobs/{job_id}")
def api_job_status(job_id: str):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found.")
        return dict(job)


@app.get("/api/download/{job_id}/{filename}")
def api_download(job_id: str, filename: str):
    safe_name = Path(filename).name
    if not safe_name.endswith(".mp3"):
        raise HTTPException(status_code=400, detail="Invalid file type.")
    target = OUTPUTS_DIR / job_id / safe_name
    if not target.exists():
        raise HTTPException(status_code=404, detail="Audio file not found.")
    return FileResponse(
        path=str(target),
        media_type="audio/mpeg",
        filename=safe_name,
    )
