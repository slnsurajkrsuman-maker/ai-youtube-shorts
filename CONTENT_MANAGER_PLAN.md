# `@UnsolvedScience_Suraj` — `$0` Content Manager & Growth Plan

- **Channel:** `@UnsolvedScience_Suraj` (`UCBtsvnUdmNA2JZHCq5Fhy5Q`) | **Country:** `US` (`United States`)
- **Niche & Language:** Dark Science, Human Body & Neuro-Psychology (`English — US Units & Spelling`)
- **GitHub Automation Repo:** `https://github.com/slnsurajkrsuman-maker/ai-youtube-shorts` (**`PRIVATE` — owner access only**)
- **YouTube Default Privacy:** **`public`** (`containsSyntheticMedia: True`, Category `28` Science & Technology)
- **Operating Cost:** **`$0 / month`** (`edge-tts`, Hyperframes, FFmpeg, GitHub Actions, YouTube Data API v3)

---

## 1. Live Channel Baseline & Audience Diagnosis (Observed Data)
- **Subscribers:** `20` (Lifetime analytics `2024-03-25` to `2026-12-18`: `27` gained, `8` lost)
- **Lifetime Channel Performance:** `358` views, `65` watch minutes, `16s` avg view duration, `60.78%` avg view %, `19` likes, `4` comments, `4` shares (~`7.54%` engagement rate tracked in `audience_metrics.json`)
- **2026 Traffic Source Breakdown (`video_traffic_source_type`):**
  - **Shorts Feed:** `154` views | `15` watch mins | `15s` avg duration | **`69.19%` avg view %**
  - **YouTube Search:** `45` views | `5` watch mins | `16s` avg duration | `46.64%` avg view %
- **Core Audience Problem Identified:**
  1. **Discovery gap (`69.19%` vs `70%+`):** Viewers tap out right around `15–16s` when pacing slows, keeping Shorts `0.81%` under the `70%+` Shorts Feed expansion zone.
  2. **Low comment trigger (`4` comments across `358` views):** Early videos lacked a specific 1-word/number reply question inside the final 4 seconds.
  3. **Identity & metadata mismatch:** Legacy `AnimationRelates` channel/short tags confuse English dark-science categorization (`IItfP8Dde1g` and channel keywords).

---

## 2. Adaptive Upload Cadence (2–3 Shorts/Day + 5–8 Min Alternate Long)

### A. Adaptive Daily Shorts (`.github/workflows/daily_shorts.yml` + `performance_gate.py`)
Configured via `audience_metrics.json` (`daily_shorts_mode: "auto"`):
- **Slot 1 (`15:00 UTC` / `10:00 AM EST` / `7:00 AM PST` / `8:30 PM IST`):** Always runs (`SHOULD_RUN=true`)
- **Slot 2 (`00:00 UTC` / `7:00 PM EST` / `4:00 PM PST` / `5:30 AM IST`):** Always runs (`SHOULD_RUN=true`)
- **Slot 3 (`03:30 UTC` / `10:30 PM EST` / `7:30 PM PST` / `9:00 AM IST`):** Performance-gated by `performance_gate.py`:
  - **Unlock Threshold:** `shorts_feed_avg_view_pct >= 70.0` AND `engagement_rate_pct >= 4.0`
  - **Current Status:** At `69.19%` avg view %, Slot 3 pauses automatically (**2 high-craft Shorts/day**) until `shorts_feed_avg_view_pct` crosses `70.0%`, then unlocks **3 Shorts/day** without changing workflows. (`workflow_dispatch` passes `--force` for manual runs anytime.)

### B. Alternate-Day Long Documentaries (`.github/workflows/alternate_long.yml`)
- **Schedule:** `0 22 * * 0,1,3,5` UTC (`5:00 PM EST` / `2:00 PM PST` Sun/Mon/Wed/Fri; `3:30 AM IST`)
- **Target Runtime:** **5 to 8 minutes** (`~820–950` words, crisp `~10–14s` visual cuts per segment)
- **Queued Topics (`long_topics_bank.json`):**
  - `ep_long_01_habits` (*7 Everyday Habits*, already published/scheduled as `JPSMLdmqB7k`)
  - `ep_long_02_brain_glitches` (*Why Your Brain Glitches Right Before You Fall Asleep* — tightened for ~6 min completion)
  - `ep_long_03_time_paradoxes` (*5 Ways Your Brain Warps Time* — ~6 min documentary queued next)

---

## 3. Constant Voice + Visual Character & Realism Upgrades (`$0`)
- **Constant Voice:** `en-US-AndrewMultilingualNeural` (**Host Suraj**) across all Shorts and Long videos, treated in `shared_assets/hk_audio.py` with `6200Hz -3.8dB` de-essing and `-52 dBFS` filtered studio room tone across pauses so cuts never feel sterile or robotic.
- **Constant Visual Character:** Dark-studio portrait `shared_assets/science_scenes/host_suraj.jpg` appears as a **circular avatar inside the host badge pill** (`generate_short.py`) and as a **`52x52` pre-baked `host_badge.jpg` HUD** beside Long video chapters (`generate_long.py`).
- **Organic Texture:** Dynamic 35mm sensor grain specks (`renderAtmo` in `generate_short.py`) and FFmpeg `noise=alls=5:allf=t` (`generate_long.py`) eliminate flat static-image stiffness.

---

## 4. February 2027 Compliance & Next Structure Checklist
1. **Default Public + Synthetic Flag:** `upload_youtube.py` sets `privacyStatus: "public"` and `containsSyntheticMedia: True` automatically.
2. **Next Short Structure (6 Stages, `80–88` words / `~40s`):** Relatable everyday problem hook (0–3s) -> Shocking physical mechanism (3–12s) -> Deepening escalation (12–24s) -> Pattern-interrupt twist card (24–31s) -> 1-line practical safeguard (31–36s) -> Specific reply/number CTA (36–40s).
3. **One Manual YouTube Studio Cleanup:** Replace legacy `AnimationRelates` channel keywords in **YouTube Studio → Settings → Channel → Basic info** (Country already `United States`) with US-focused dark-science keywords (`unsolved science`, `neuroscience facts`, `human body facts`, `sleep science`, `psychology facts`, `science explained`, `brain facts`, `weird science`). Set **Upload defaults → Advanced settings → Video language** to **`English (United States)`**.
