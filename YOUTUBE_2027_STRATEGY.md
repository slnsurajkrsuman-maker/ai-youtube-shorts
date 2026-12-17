# February 2027 YouTube Policy & Realism Strategy

Applies to `@UnsolvedScience_Suraj` (`UCBtsvnUdmNA2JZHCq5Fhy5Q`) across `.github/workflows/daily_shorts.yml`, `.github/workflows/alternate_long.yml`, `upload_youtube.py`, `generate_short.py`, and `generate_long.py`.

---

## 1. Synthetic / Altered Media Compliance
- **API Metadata:** `upload_youtube.py` defaults to `privacyStatus: "public"` and sets `status.containsSyntheticMedia = True` automatically on every Short and Long upload (with clean fallback logging if an API field rejects).
- **Factual Integrity:** Scripts focus on real peer-reviewed mechanisms (hypnic myoclonus, Caputo strange-face illusion, chronostasis, REM atonia) rather than sensational misinformation or fabricated statistics.

---

## 2. Constant Voice + Visual Character Identity (`$0`)
- **Consistent Voice:** Every upload speaks with `en-US-AndrewMultilingualNeural` (**Host Suraj**), keeping tone calm, conversational, and authority-driven.
- **Organic Audio Realism (`shared_assets/hk_audio.py`):**
  - Clause-level micro-rate variation (`+1%`, `0%`, `-1%`, `-2%`) + explicit breath pauses
  - `6200Hz` (`-3.8dB`) de-essing to soften metallic TTS sibilance
  - Continuous `-52 dBFS` filtered low-passed studio room tone layered cleanly through pauses so spoken lines sound recorded inside a quiet dark studio
- **Consistent Character Presence:**
  - `shared_assets/science_scenes/host_suraj.jpg` (`1080x1920` cyan dark-studio host portrait) is embedded inside:
    - Shorts (`generate_short.py`): circular avatar inside the top `.host-pill` strip alongside live audio level bars
    - Long (`generate_long.py`): pre-baked `52x52` `assets/host_badge.jpg` HUD beside the top-left `chapter_tag` pill
- **Anti-Static Visual Realism:**
  - Shorts: floating depth motes + 24fps procedural 35mm sensor grain specks (`renderAtmo(t)`)
  - Long: `1920x1080` Ken Burns motion, multi-palette color grades, corner HUD telemetry, and subtle FFmpeg sensor grain (`noise=alls=5:allf=t`)

---

## 3. Realistic Verification Before Any Scale-Up
- **No blind spamming:** `performance_gate.py` enforces a retention floor (`70.0%` Shorts Feed avg view % + `4.0%` engagement) before scaling from `2` to `3` daily Shorts.
- **Private Automation Repo:** All prompts, banks, and upload scripts remain inside `https://github.com/slnsurajkrsuman-maker/ai-youtube-shorts` (`PRIVATE`), while rendered videos publish `public` cleanly to YouTube.
