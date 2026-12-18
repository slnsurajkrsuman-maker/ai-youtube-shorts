# Adding Channel #2 For `$0` Inside This Same Private Repository

Because `cleanup_published_storage.yml` now runs **2 targeted sweeps/day (`18:25 UTC` & `06:45 UTC`)**, this private repo uses ~`60` cleanup min/mo instead of ~`360` min/mo, leaving **`~1,250+` free Linux minutes/month** inside GitHub Free's `2,000` min/mo private-repo allowance for a second channel.

## What Shared vs. Isolated Files Channel #2 Uses
- **Shared (0 extra cleanup/monitor minutes):**
  - `.github/workflows/cleanup_published_storage.yml` automatically prunes any `youtube-short-*` or `youtube-long-*` artifact >= `3.0h` old from both channels.
  - Shared `generate_short.py`, `generate_long.py`, `upload_youtube.py`, and `ffmpeg`/Chromium runner pipeline.
- **Isolated per Channel #2 (`channels/ch2/`):**
  - `channels/ch2/topics_bank.json` & `channels/ch2/topics_state.json`
  - `channels/ch2/published_registry.json`
  - GitHub Repository Secrets: `YT2_CLIENT_ID`, `YT2_CLIENT_SECRET`, `YT2_REFRESH_TOKEN`

## Example Command Used by Channel #2 Workflow
```bash
python cloud_run_next.py \
  --mode short \
  --bank channels/ch2/topics_bank.json \
  --state channels/ch2/topics_state.json \
  --registry channels/ch2/published_registry.json \
  --channel-tag ch2
```

When ready to launch Channel #2, tell the agent the Channel #2 handle/niche/language and authorize its OAuth account to activate it cleanly.
