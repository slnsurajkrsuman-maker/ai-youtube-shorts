# UnsolvedScience_Suraj — Feb 2027 Growth & Content Strategy

## 1. Target Audience & Their 4 Core Problems
- **Channel Niche:** English Dark Science, Everyday Body/Sleep Habits & Unexplained Phenomena (`@unsolvedscience_suraj`, Category `28` Science & Technology).
- **Target Audience:** Curious 16–35 mobile/nighttime learners looking for quick answers to strange physical symptoms, broken sleep, and mind-bending science mysteries.
- **4 Problems That Kill Retention (What We Fixed):**
  1. **1.5-second swipe-aways:** Abstract intros (*"Today we discusspareidolia..."*) fail; viewers stop for **personal daily pain points** (*"Ever woken up tired after 8 hours?"*, *"Ever seen shapes move in a dark bedroom?"*).
  2. **Robotic TTS fatigue:** Unpaused sentences rush straight over commas and dashes. Using `en-US-AndrewMultilingualNeural` + clause splitting with `110–210ms` natural breath pauses and subtle beat pitch shifts (`-2Hz` to `+1Hz`) fixes flat robotic rhythm.
  3. **No constant host/character anchor:** Random disconnected visuals trigger YouTube's **"Inauthentic Content"** scrutiny. Keeping **Host Suraj** (constant `AndrewMultilingualNeural` voice + consistent dark-studio HUD/waveform + `HOST: SURAJ` outro sign-off) builds brand trust and avoids repetitive slop flags.
  4. **Weak generic CTAs:** Begging for likes gets ignored. Specific curiosity-driven binary questions (`Comment YES or NO` / `Comment 1 to 7`) + explicit **Shorts → 9-Minute Long Documentary** funnels drive both engagement and watch hours.

---

## 2. YouTube Policy Changes (Effective February 1, 2027)
1. **Dual YPP Qualification:** Either **20M Shorts views in 90 days** OR **8,000 long-form watch hours in 365 days**.
   - **3 Daily English Shorts** (`9 AM`, `2 PM`, `8 PM IST`, `30–36s`) maximize Shorts reach & subscriber velocity.
   - **Alternate-Day 8–10 Min English Long Videos** (`6:30 PM IST` Mon/Wed/Fri/Sun, `1920x1080`) compound **8,000 watch hours** & mid-roll monetization.
2. **Strict "Inauthentic Content" Policy:** Zero static slideshows or unedited AI templates. Every Short & Long video includes continuous sub-pixel motion, telemetry HUDs, chapter banners, word-synced highlights, and human-like vocal pauses.
3. **Synthetic Content Disclosure:** Uploads default to `Public` (`YT_PRIVACY: public`) and automatically pass `containsSyntheticMedia: true` in `upload_youtube.py` (with YouTube Studio verification available anytime).

---

## 3. Repeatable Audience-First Structure
1. **0–3s Common-Problem Hook** (`rate: +2%`, `pitch: +1Hz`) — Instant personal symptom or myth challenge.
2. **3–9s Empathy & Baseline** (`rate: +0%`, `pitch: +0Hz`) — Relate directly to the viewer's everyday experience.
3. **9–21s Visual Science Mechanism** (`rate: -1% to +2%`, `pitch: +0Hz / -1Hz`) — Real biology/physics with live HUD metric.
4. **21–27s Silence Drop + Core Reveal** (`pause_after: 0.42s`, `rate: -2%`, `pitch: -2Hz`) — Dramatic breath drop + clear truth card.
5. **27–31s 10-Second Tonight Fix** — Immediate practical takeaway viewers share or save.
6. **31–36s Constant Host Growth CTA** (`rate: +1%`, `pitch: +1Hz`) — *"I'm Suraj..."* personal sign-off + 1-word poll comment + subscribe/long-episode funnel.
