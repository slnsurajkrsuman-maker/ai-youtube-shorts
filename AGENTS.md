# AI Video Editor Rules

- Run `video-use` with the Python inside its `.venv`:
  `.\.agents\skills\video-use\.venv\Scripts\python.exe`
- Use free local voice and transcription tools instead of paid APIs when no `ELEVENLABS_API_KEY` is set:
  - Transcription (word-level timestamps): use local `whisper-cpp` (`hyperframes transcribe`, with `HYPERFRAMES_WHISPER_PATH` pointing to `whisper-cli.exe`).
  - Voiceover / TTS: use local `Kokoro` (`kokoro-onnx` + `soundfile`) or `edge-tts` (`hi-IN-MadhurNeural` / `hi-IN-SwaraNeural`) with natural pitch (`+0Hz`), proper hooks, comma pauses, and beat-specific pacing (no robotic monotone or chopped breaths).
- When the user says **"edit my video"**:
  1. Use `video-use` to analyze and cut `clip.mp4` (removing pauses, filler words, and bad takes) using local transcription if no ElevenLabs key is configured.
  2. Use `hyperframes` to add word-by-word captions and a hook title at `1080x1920` and `30 fps`.
  3. Show the user the plan first, then a preview, and render `reel.mp4` only after the user approves.

## Story Structure, Audience Growth & YouTube Feb 2027 Policy Rules
- **Target Audience & Problem:** Address a relatable real-life habit or late-night fear in the first 3 seconds so viewers don't swipe away.
- **Consistent Character & Realistic Visuals:** Keep one consistent main character/narrator across all scenes (anchor portrait + matched character scenes) synced with the voice, avoiding flat cartoon shapes or unrelated stock slides.
- **5-Part Shorts/Reels Structure:**
  1. **0–3.5s Hook:** Direct relatable question or rule with a crisp visual hook.
  2. **3.5–13s Setup:** Anchor protagonist + clear stakes/rule.
  3. **13–30s Escalation:** 2–3 tight sensory beats with shifting voice pacing and sound design.
  4. **30–39s Climax Twist:** Silence drop before the reveal, then fast visual + audio payoff.
  5. **39–48s Growth CTA:** Natural curiosity/discussion prompt (comment question + Part 2 / Subscribe invite) without spammy engagement bait.
- **YouTube Feb 2027 Policy Compliance:**
  - Avoid "inauthentic content" flags (no static slideshows or generic recycled templates—use continuous motion, layered cinematography, dynamic pacing, and original storytelling).
  - Remind the creator to toggle YouTube Studio's **"Altered or synthetic content"** disclosure when uploading photorealistic AI-generated scenes.
