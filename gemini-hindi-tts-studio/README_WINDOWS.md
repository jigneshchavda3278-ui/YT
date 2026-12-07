# Hindi AI Voice Over Generator (Gemini 3.1 Flash TTS) — Windows Setup Guide

## 1. Prerequisites
- **Python 3.10+** (already installed at `C:\Users\JIGNESH\AppData\Local\Programs\Python\Python312\python.exe`)
- **FFmpeg** (installed via `winget install Gyan.FFmpeg`)
- **Google Gemini API Key** from Google AI Studio (`https://aistudio.google.com/apikey`)

## 2. Setup Steps (PowerShell)
```powershell
cd C:\YT_Project\YT_3\YT_3\gemini-hindi-tts-studio

# 1. Create and activate virtual environment (if not already created)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Configure your API key securely in .env (never exposed to frontend)
Copy-Item .env.example .env
# Edit .env and replace your_gemini_api_key_here with your real GEMINI_API_KEY
```

Or set the environment variable directly in PowerShell for the current session:
```powershell
$env:GEMINI_API_KEY = "YOUR_REAL_KEY"
```

## 3. Run the Web Application
```powershell
cd C:\YT_Project\YT_3\YT_3\gemini-hindi-tts-studio
.\.venv\Scripts\uvicorn.exe app:app --host 127.0.0.1 --port 8000
```
Then open **http://127.0.0.1:8000** in your browser.

## 4. Features
- Uses official `google-genai` SDK with `gemini-3.1-flash-tts-preview` (`response_modalities=["AUDIO"]`).
- Default narrator voice: `Alnilam` (Firm, deep male narrator) with mythology storytelling prompt instructions for Hindi & Sanskrit pronunciation.
- Sentence-safe Hindi chunking (`।`, `.`, `?`, `!`, line breaks) so sentences are never cut mid-way.
- Individual chunk MP3 downloads + auto-merged `complete_voiceover.mp3` normalized to `-16 LUFS`.
