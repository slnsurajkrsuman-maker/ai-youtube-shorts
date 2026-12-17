# 100% Free Automation & Cloud Automation Guide

## Option 1: Free Cloud Automation (GitHub Actions + Free YouTube Data API v3)
Runs 3x daily for Shorts (**9:00 AM, 2:00 PM & 8:00 PM IST**, `30 3,8,14 * * *` UTC) and alternate days for 8–10 min Long Videos (**6:30 PM IST** Mon/Wed/Fri/Sun, `0 13 * * 0,1,3,5` UTC) on GitHub's cloud servers even when your PC is turned off.

- **Cost:** `$0` (GitHub Actions gives `2,000` free minutes/month on private repos like `slnsurajkrsuman-maker/ai-youtube-shorts`, and our 3x Shorts + alternate-day Long schedule uses ~460–520 mins/month; Google YouTube Data API v3 gives `10,000` free quota units/day = ~6 free video uploads/day).
- **Feb 2027 Policy Safe & Public by Default:** Uploads default to **Public** (`YT_PRIVACY: public`) with `containsSyntheticMedia: true` set automatically via YouTube Data API v3.

### 5-Minute Setup
1. **Push this folder to a GitHub repository** (`.gitignore` already excludes `.env`, `client_secret.json`, and large local `.mp4` drafts while keeping `shared_assets/`, `.github/workflows/daily_shorts.yml`, and scripts).
2. **Create a Free YouTube API OAuth Client** (optional — if skipped, GitHub Actions still renders `short.mp4` and attaches it as a downloadable Artifact for 14 days):
   - Open [Google Cloud Console](https://console.cloud.google.com/) -> Create Project -> Enable **YouTube Data API v3**.
   - Under **APIs & Services -> Credentials**, create an **OAuth Client ID (Desktop app)** and download `client_secret.json` into this folder.
   - Install Google auth libs once locally and get your refresh token:
     ```powershell
     pip install google-api-python-client google-auth-oauthlib
     python upload_youtube.py --auth-only --client-secrets client_secret.json
     ```
   - In your GitHub repo **Settings -> Secrets and variables -> Actions**, add the 3 secrets printed (`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`).
3. **Run Anytime:** Go to your GitHub repo **Actions -> Daily YouTube Shorts Cloud Automation -> Run workflow** (or wait for the 9:00 AM / 5:00 PM IST schedule).

---

## Option 2: Other 100% Free Automation Tools
1. **n8n (Self-Hosted Open Source — `$0`):** Visual drag-and-drop workflow builder you can run locally via Docker (`npx n8n` or Docker). Great for connecting Schedule -> Run `generate_short.py` -> YouTube Upload -> Telegram/Discord alert.
2. **Make.com (Free Cloud Plan — 1,000 ops/month):** Good free visual cloud alternative if you want Google Drive -> YouTube Studio triggers without coding.
3. **Antigravity Built-in Automation (Already Configured — `$0`):** Enable **Daily YouTube Shorts Generator** in your Automations dashboard to generate fresh AI scripts + videos directly on your PC at 9:00 AM & 5:00 PM IST.
