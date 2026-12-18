# Channel #2: `@TheWealthLab-Suraj` (`UCsvHrr4kuqFmlO4v7MwydCA`) — `$0` Setup

Running inside the same **private** GitHub repo (`2,000` free Linux min/month shared with `@UnsolvedScience_Suraj`):
- **Category:** `27` (Education — US Personal Finance, Investing, FICO Credit & Compound Math)
- **Voice & Visual Identity:** `en-US-AndrewMultilingualNeural` (Host Suraj) + official Wealth Lab flask logo (`shared_assets/wealth_scenes/channel_logo.jpg`) + custom dark-luxury finance scenes (`shared_assets/wealth_scenes/*.jpg`)
- **US Prime-Time Staggered Schedule:**
  - **Shorts (`ch2_daily_shorts.yml`):** `10:30 AM EST / 7:30 AM PST` (`15:30 UTC`) & `7:30 PM EST / 4:30 PM PST` (`00:30 UTC`)
  - **Alternate Longs (`ch2_alternate_long.yml`):** `5:30 PM EST / 2:30 PM PST` (`22:30 UTC`) **Tue / Thu / Sat** (opposite Channel #1's Sun/Mon/Wed/Fri)
  - **Shared 3h Storage Cleanup:** `cleanup_published_storage.yml` (`18:55 UTC` & `06:45 UTC`) prunes both channels' `youtube-short-*` and `youtube-long-*` artifacts >= `3.0h` after upload.
- **GitHub Secrets Needed:** `YT2_CLIENT_ID`, `YT2_CLIENT_SECRET`, `YT2_REFRESH_TOKEN`
  ```bash
  python upload_youtube.py --auth-only --reauth --client-secrets client_secret.json --token-file channels/ch2/yt_token_ch2.json --secret-prefix YT2_ --token-meta-path channels/ch2/token_meta.json --sync-gh-repo slnsurajkrsuman-maker/ai-youtube-shorts
  ```
