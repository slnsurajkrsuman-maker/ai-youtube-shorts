# UnsolvedScience_Suraj — AI Video Editor & Cloud Pipeline Rules

- Run `video-use` with the Python inside its `.venv`:
  `.\.agents\skills\video-use\.venv\Scripts\python.exe`
- Use free local/cloud voice and transcription tools instead of paid APIs when no `ELEVENLABS_API_KEY` is set:
  - Transcription (word-level timestamps): local `whisper-cpp` (`hyperframes transcribe`, with `HYPERFRAMES_WHISPER_PATH` pointing to `whisper-cli.exe`).
  - Voiceover / TTS: constant host voice **"Suraj"** via `edge-tts` (`en-US-AndrewMultilingualNeural` default, or local `Kokoro-82M`), processed through `hk_audio.synth_natural_vo()` with natural comma-breath splitting (`110–210ms` micro-pauses), beat-calibrated pitch contours (`-2Hz` to `+1Hz`), and broadcast warmth EQ (never robotic monotone).
- When the user says **"edit my video"**:
  1. Use `video-use` to analyze and cut `clip.mp4` (removing pauses, filler words, and bad takes) using local transcription if no ElevenLabs key is configured.
  2. Use `hyperframes` to add word-by-word captions and a hook title at `1080x1920` and `30 fps`.
  3. Show the user the plan first, then a preview, and render `reel.mp4` only after the user approves.

## Story Structure, Audience Growth & YouTube Feb 2027 Policy Rules
- **Target Audience & Common Problem:** Address a real daily problem viewers face tonight or this morning (poor sleep, daytime brain fog, night sensory glitches, harmless-looking body habits) inside the **first 2.5 seconds** so curious viewers (16–35) stop scrolling.
- **Constant Host Voice & Character Identity:** Keep one constant narrator voice (`en-US-AndrewMultilingualNeural` — Host **Suraj**) paired with consistent **Host Suraj** visual HUD signature (`SURAJ • UNSOLVED SCIENCE` badge, reactive waveform bars, and dark-science visual consistency across all Shorts and Long videos).
- **6-Stage Retention & Conversion Structure:**
  1. **0–3s Problem Hook:** Call out a real symptom or habit hurting the viewer today.
  2. **3–9s Relatable Empathy:** Validate the viewer's real-life experience (no textbook intro).
  3. **9–21s Science Mechanism:** Explain the physiological/physical cause with concrete data badges.
  4. **21–27s Silence Drop + Reveal:** `0.45s` breath silence, subtle tone shift (`-2Hz`), sharp truth card.
  5. **27–32s 10-Second Actionable Fix:** Give one practical fix they can apply immediately tonight.
  6. **32–36s Dual-Goal CTA Funnel:** Personal sign-off from Host Suraj combining an easy specific comment prompt + Subscribe/Watch Long Episode funnel.
- **YouTube Feb 2027 Policy Compliance:**
  - Avoid "inauthentic content" flags (no static slideshows, copied tags like `AnimationRelates`, or flat templated TTS—use continuous camera motion, dynamic HUD data overlays, comma-paused narration, and consistent host branding).
  - Always upload `Public` by default (`YT_PRIVACY: public`, with `containsSyntheticMedia: true` set automatically in `upload_youtube.py` for Feb 2027 YouTube Studio Altered/Synthetic Content compliance) whenever photorealistic AI visuals are included.
