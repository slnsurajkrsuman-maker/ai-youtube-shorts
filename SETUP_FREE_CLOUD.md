# `$0` Private GitHub Cloud Automation Setup (`@UnsolvedScience_Suraj`)

Automation runs completely free on GitHub Actions even when your PC is powered off, inside your **private** repository:
`https://github.com/slnsurajkrsuman-maker/ai-youtube-shorts` (`visibility: PRIVATE`).

---

## 1. Required GitHub Actions Secrets (`Settings -> Secrets and variables -> Actions`)
- `YT_CLIENT_ID`
- `YT_CLIENT_SECRET`
- `YT_REFRESH_TOKEN`

*(Local credentials such as `client_secret*.json`, `yt_token.json`, and `.env` are gitignored and never pushed to GitHub.)*

---

## 2. Active Cloud Workflows
1. **`.github/workflows/daily_shorts.yml`**
   - Triggers (US Prime Time):
     - `0 15 * * *` (`10:00 AM EST` / `7:00 AM PST` / `8:30 PM IST` — Slot 1, always runs)
     - `0 0 * * *` (`7:00 PM EST` / `4:00 PM PST` / `5:30 AM IST` — Slot 2, always runs)
     - `30 3 * * *` (`10:30 PM EST` / `7:30 PM PST` / `9:00 AM IST` — Slot 3, conditional via `performance_gate.py`)
     - `workflow_dispatch` (passes `--force` for immediate manual upload)
   - Env: `YT_PRIVACY: public`, `PYTHONUTF8: 1`
   - Adaptive logic reads `audience_metrics.json`: Slot 3 publishes only when `shorts_feed_avg_view_pct >= 70.0` AND `engagement_rate_pct >= 4.0`. Otherwise Slot 3 skips cleanly to protect channel average retention.

2. **`.github/workflows/alternate_long.yml`**
   - Trigger: `0 22 * * 0,1,3,5` (`5:00 PM EST` / `2:00 PM PST` Sun/Mon/Wed/Fri; `3:30 AM IST`) + `workflow_dispatch`
   - Env: `YT_PRIVACY: public`, `PYTHONUTF8: 1`
   - Generates next queued `5 to 8 minute` science documentary from `long_topics_bank.json`, updates `long_topics_state.json`, and uploads `public` with `containsSyntheticMedia: True`, custom `1280x720` thumbnail, and timestamped chapters.

---

## 3. Optimized 2-Channel Budget (`<= 2,000` Free Private GitHub Minutes/Month)
- **`cleanup_published_storage.yml`** now runs **2 targeted sweeps/day (`18:25 UTC` and `06:45 UTC`)** instead of 12/day — cutting cleanup usage from `~360` min/mo down to **`~60` min/mo** (`~300` min/mo saved) while still pruning artifacts >= `3.0h` after upload.
- With this optimization, **Channel #1** uses roughly `~600–750` min/mo (`2` Shorts/day + alternate-day Longs + monitor + shared cleanup), leaving **`~1,250+` min/mo free** inside the same private repository to add a **2nd YouTube channel** (`--bank`, `--state`, `--registry`, `--channel-tag` in `cloud_run_next.py` — see `channels/SECOND_CHANNEL_SETUP.md`).

---

## 4. Refreshing `audience_metrics.json`
After checking weekly YouTube Studio Analytics, update `shorts_feed_avg_view_pct` and `engagement_rate_pct` inside `audience_metrics.json` (or push an update from Antigravity). Once Shorts Feed retention reaches `70.0%+`, Slot 3 activates automatically on the next `10:30 PM EST` (`03:30 UTC`) cron run.
