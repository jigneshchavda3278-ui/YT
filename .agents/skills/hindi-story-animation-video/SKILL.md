---
name: hindi-story-animation-video
description: >-
  Complete end-to-end pipeline and visual/audio format for creating 2D flat-vector
  animated Hindi storytelling videos (SHORT 9:16 and LONG 16:9) with animated
  parallax backgrounds, puppet SVG characters, Gemini TTS / edge-tts Hindi male
  narration, Whisper word-synced captions, procedural BGM/SFX, Remotion rendering,
  thumbnails, and YouTube metadata.
---

# Hindi Story Animation Video (Production Format & Pipeline)

This skill defines the exact visual format, animation architecture, audio pipeline, and Windows execution workflow stored in `c:\YT_Project\YT_3\YT_3\video-template\` and `c:\YT_Project\YT_3\YT_3\gemini-hindi-tts-studio\`.

---

## 1. Modes & Target Specs

| Setting | SHORT | LONG |
|---|---|---|
| Aspect & Resolution | `9:16`, `1080x1920` | `16:9`, `1920x1080` |
| FPS | `30` | `30` |
| Length | `30s – 3.5 min` (dramatic story: `150–200s`) | `20 – 30 min` |
| Script | `80–220` words (`350–450` words for `150–200s`) | `3000–4500` words |
| Scenes | `6–14` (`25–35` scenes of `5–8s` for `150–200s`) | `40–90` (`15–40s` each) |
| Hook | First `10s` (`2–3` scenes, `3–4s` each, `25–30` words) | First `30s` |
| Render Strategy | Single `MainVideo` pass (`480p` preview optional -> `1080x1920` final) | Scene-by-scene (`scene-001.mp4` ...) then FFmpeg concat |

### Short (1080x1920) Safe-Area Layout Zones
- **Top 8% clear (`0–154px`)** & **Bottom 15% clear (`1632–1920px`)** for app UI overlays.
- `y = 158px`: Location / context pill (`location_label`).
- `y = 215px` (`345px` in Hook): Upper `<TypewriterText />` box (max 2–3 lines, word-by-word reveal synced to voice, key words highlighted in teal `#5ee0c8` and gold `#f6c953`).
- **Typography (Offline Local WOFF2):** Host official Google Fonts **Noto Sans Devanagari** (`400, 500, 600, 700, 800`, `font-display: swap`) locally in `remotion/public/fonts/*.woff2` and load once via `remotion/src/fonts.ts` (`ensureNotoSansDevanagariLoaded()`) so all video text (`TitleCard`, `TypewriterText`, `SceneView`, `Thumbnail`, `Props`) renders offline without network dependency.
- `y = 425px` (`175px` in Hook): `<TitleCard />` (big teal title `#5ee0c8` + smaller cream subtitle `#f7ecd5` in pill, `0.5s` scale-in + fade).
- `y = 560–1410px`: Main animated stage for characters & props (ground line at `y = 1435px`; place characters at `y = 1150` single `scale=1.3`, `y = 1180` dual `scale=1.06`, `y = 1215` triple `scale=0.88`).
- **No Duplicate Bottom Caption Box:** Do NOT render a second caption box at the bottom of the video — keep only the upper `<TypewriterText />` on screen (still generate `output/subtitles.srt` separately for YouTube upload).

---

## 2. Animated Visual Format (Style Bible)

### 2.1 Animated Backgrounds (`Background.tsx`)
Never use a static flat backdrop. Every scene renders:
1. **Mood Gradient + Drifting Radial Cosmic Glow:** Moods `day`, `dawn`, `dusk`, `night`, `battle`, `fire` in deep brown/maroon/indigo palettes (`#291709`, `#2f1409`, `#101426`) with pulsing & vertically drifting radial glow.
2. **Twinkling Starfield:** Animated opacity stars for `night` and `dusk` moods.
3. **Diagonal Divine Light Beams:** Gently swaying golden light shafts for `dawn` and `day` moods.
4. **Two Parallax Drifting Mist/Cloud Layers:** Translucent ellipses scrolling horizontally across the mid-ground (`mistShift1`, `mistShift2`).
5. **Parallax Mountain Silhouettes:** Two layered SVG mountain ranges swaying horizontally with subtle depth + grounded stage floor at `y = 1435px`.
6. **Animated Dust / Rising Ember Particles (`Particles`):** Driven by `@remotion/noise` (`noise2D`), rising upward on `fire` / `battle` moods.

### 2.2 Original Flat-Vector Puppet Characters (`Character.tsx`)
- Build 100% original SVG rigs with articulated joints (`leftArmRot`, `rightArmRot`, `bodyTilt`, `floatY`), breathing idle bounce (`Math.sin(frame * 0.11) * 4`), large stylized round heads, tilak/tripundra, golden crowns/mukut, jewelry, maroon/saffron garments, and warm radial aura when `glow=true`.
- Support 7 expressions: `neutral`, `happy`, `angry`, `sad`, `shocked`, `fierce`, `confident`.
- Support `disableEntry={true}` so `frame=0` `<Still>` thumbnail renders show characters at `opacity: 1` (not faded out by entry animation!).
- Layer back hair (e.g. Mohini's flowing hair) behind torso/arms so necklaces and garments remain clean.
- Document every character's palette and traits in `characters/character_sheet.md`.

### 2.3 Animated Props, Sun & Kathputli Strings (`Props.tsx`, `Sun.tsx`, `Strings.tsx`)
- `Sun`: Rotating alternating long/short rays + pulsing radial halo.
- `cosmic_rings`: Counter-rotating dashed concentric mandala circles.
- `boon_aura`: Pulsing golden/ember energy rings.
- `havan_fire` / `fire_sparks`: Flickering multi-layer flames & sparks.
- `vs_split`: Vertical dashed divider + pulsing central `VS` medallion.
- `scroll_frame`: Subtle glowing dashed Puranic manuscript frame.
- `Strings`: Swaying dashed golden puppet strings descending from top (`y=0`) for fate/curse/illusion moments.

### 2.4 Motion & Camera
- Slow continuous camera per scene: `zoom_in` (`1.0 -> 1.07`), `zoom_out` (`1.07 -> 1.0`), `pan_up`, `pan_left`, `pan_right`.
- Smooth cross-fade (`0.3–0.4s`) on story scenes; instant punch cuts on Hook scenes `1–3`.
- Keep exact 1-to-1 frame alignment with `manifest.json` (`<Sequence from={...} durationInFrames={...}>` + single `<Audio src={staticFile("audio/master_mix.wav")} />`) so audio and captions never drift.

---

## 3. Research, Script & Hook Rules

1. **Research (`facts.md`):** Gather verified facts and scripture/source citations first. When Puranic, epic, or folk traditions differ (e.g., *Valmiki Ramayana* vs *Kamba Ramayana*/folklore, or *Bhagavata Purana* Vrikasura/Brahmachari vs popular Mohini dance retelling), explicitly distinguish them in narration using `"कुछ कथाओं के अनुसार..."` and never present later folklore as original canon.
2. **Respectful Tone:** Use respectful, balanced language for all deities, scriptures, and communities.
3. **Hook (First 10s for Short):**
   - Narration starts at `0.02s` (trim leading silence!). No logo/intro card.
   - 2–3 fast scenes (`3–4s` each, `~25–30` words total) showing the dramatic contrast/stakes and ending with a sharp curiosity question.
   - Big teal title (`#5ee0c8`), dramatic visual clash, and `dhol_impact` / `fire_whoosh` SFX.
4. **Script (`script/script.md` & `manifest.json`):** Simple conversational Hindi, short single-idea sentences, Hindi words for numbers (`सौ योजन`, `सात`, `हज़ार`), and `highlight_words` targeted only at key names/concepts.

---

## 4. Hindi Voiceover, Timestamps & Audio Mix Pipeline

### 4.1 TTS Generation (`gemini-hindi-tts-studio` or `edge-tts`)
- **Primary (Gemini TTS):**
  - Use official `google-genai` SDK with `http_options={"api_version": "v1alpha"}` and `response_modalities=["AUDIO"]`.
  - Model: `gemini-3.1-flash-tts-preview` (batch fallback: `gemini-2.5-flash-preview-tts`).
  - **Default Voice & Language:** `voice_name: "Algenib"` (Male, Gravelly, official Google prebuilt voice) with `SpeechConfig(language_code="hi-IN", ...)`. Keep voice selectable in the UI.
  - **Mandatory Narration Prompt Style:** Deep, powerful Indian male narration; mature storyteller character (35–40 years); clear, fluent Hindi pronunciation; accurate Sanskrit pronunciation; cinematic emotional expressions; natural pauses and dramatic emphasis; devotional mythology storytelling delivery.
  - Decode `inline_data.data` (`audio/L16;rate=24000` raw PCM -> WAV -> 192kbps MP3 via FFmpeg).
  - **Free Tier Quota Strategy:** `gemini-3.1-flash-tts-preview` Free Tier has `3 RPM` and `10 RPD`. For 25–35 scenes:
    - Batch scenes in 2–3 API calls separated by `"\n\n... \n\n"`, then split 1-to-1 cleanly on silence gaps via `pydub.silence.detect_nonsilent(seg, min_silence_len=1200, silence_thresh=-40)`.
    - Always fail fast on `PerDay` 429 quota errors; backoff-retry (`>= 18s`) on per-minute 429s.
    - Never expose `GEMINI_API_KEY` in frontend code; keep it in `.env`.
- **Fallback (Free Unlimited):** `edge-tts` (`hi-IN-MadhurNeural`) with `WordBoundary` events if Gemini quota/key is unavailable.

### 4.2 Word Alignment, Normalization, BGM & Subtitles
- **Word Timestamps:** Run `faster-whisper` (`small`, `language="hi"`, `word_timestamps=True`) passing a **16kHz float32 NumPy array** directly (avoids PyAV `metadata_errors` bug on `av>=19`). Map evenly onto script words; fallback to proportional Devanagari character weights.
- **Scene Padding:** `duration_frames = max(30, round((audio_dur + pad) * 30))` (`pad = 0.25s` for hook, `0.42s` for story).
- **Audio Processing:** Trim silence (`pad_start=0.02s` on Scene 1), FFmpeg `highpass=f=70` + compressor, normalize to `-16 LUFS` (`pyloudnorm`), peak limit `0.89`.
- **Procedural BGM & SFX (`numpy` + `soundfile`, CC0/original):**
  - Ambient tanpura drone + slow dhol pulse (`epic_ambient_dhol.wav`), ducked `-18 to -20 dB` under voice using an O(N) `np.cumsum` box-filter envelope (never `np.convolve` on long arrays).
  - Procedural SFX: `dhol_impact.wav`, `whoosh.wav`, `fire_whoosh.wav`, `glow_chime.wav`, `sword_clink.wav`.
- **Outputs:** `remotion/public/audio/master_mix.wav`, `output/subtitles.srt` (4-word chunks via `srt`), and updated `manifest.json`.

---

## 5. Project Folder Structure & Reusable Templates

```text
projects/<topic-slug>/
  facts.md
  manifest.json
  credits.md
  characters/character_sheet.md
  script/script.md, generate_audio.py
  audio/
  assets/music/, assets/sfx/
  remotion/
    package.json, tsconfig.json, remotion.config.ts
    public/audio/master_mix.wav
    src/
      index.ts, Root.tsx, MainVideo.tsx, Thumbnail.tsx, types.ts
      components/
        Background.tsx, Character.tsx, Props.tsx, Sun.tsx, Strings.tsx,
        TitleCard.tsx, TypewriterText.tsx, SceneView.tsx
  output/
    final_video.mp4
    subtitles.srt
    thumbnail_1.png, thumbnail_2.png
    youtube_metadata.md
```

Reference implementations in workspace:
- Reusable Video & Remotion Template (with animated backgrounds, components, audio scripts, and pre-installed Chrome Headless Shell): `c:\YT_Project\YT_3\YT_3\video-template\`
- Gemini TTS Studio web app: `c:\YT_Project\YT_3\YT_3\gemini-hindi-tts-studio\`

---

## 6. Windows Execution & Remotion Gotchas

1. **PowerShell Commands:** Use `npm.cmd` and `npx.cmd` (execution policy blocks `npm.ps1` / `npx.ps1`).
2. **Python Path:** Use `C:\Users\JIGNESH\AppData\Local\Programs\Python\Python312\python.exe` (or project `.venv\Scripts\python.exe`), not the Windows Store `python` stub.
3. **FFmpeg Path:** Prepend `C:\Users\JIGNESH\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.1-full_build\bin` to `PATH` before importing `pydub`.
4. **Remotion Composition IDs:** Only `[a-zA-Z0-9-]` allowed — convert underscores to hyphens (`scene.id.replace(/_/g, "-")`).
5. **Remotion Browser & Render:** Run `npx.cmd remotion browser ensure` and renders (`remotion still` / `remotion render`) with network/port-binding enabled (`BypassSandbox: true` if sandboxed).
6. **Exact Render Flags:**
   - `npx.cmd remotion render src/index.ts MainVideo ..\output\final_video.mp4 --codec=h264 --audio-codec=aac --audio-bitrate=192k --pixel-format=yuv420p --concurrency=4`
   - `npx.cmd remotion still src/index.ts Thumbnail1 ..\output\thumbnail_1.png`
   - `npx.cmd remotion still src/index.ts Thumbnail2 ..\output\thumbnail_2.png`

---

## 7. Mandatory Quality Verification & Metadata

1. **Type-Check:** `.\node_modules\.bin\tsc.cmd --noEmit` must pass with 0 errors.
2. **Stream Check (`ffprobe`):** Verify duration (`<= 3.5 min` for Short), `1080x1920`, `30/1` fps, `h264`, `aac` ~192kbps.
3. **Visual Frame Inspection:** Render/extract sample frames across Hook, mid-story, special props, and Outro (`ffmpeg -ss <t> -i final_video.mp4 -frames:v 1`) and inspect with `read_file` to confirm crisp Devanagari matras, zero clipping/overlap, safe-area compliance, and visible characters on Thumbnails.
4. **Metadata (`output/youtube_metadata.md`):** 3 Hindi title options under 60 chars (with `#Shorts` for Shorts), 2-line hook description + sources + AI disclosure, 15–20 Hindi/English tags, 3–5 hashtags.
5. **Manifest Status:** Update all scenes to `status: "done"` after verification.
