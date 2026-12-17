"""Selects the next unposted topic from cloud_topics_bank.json, renders short.mp4,
and optionally uploads to YouTube as Private if YT_REFRESH_TOKEN is configured.
"""
import datetime
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
BANK_PATH = os.path.join(ROOT, "cloud_topics_bank.json")
STATE_PATH = os.path.join(ROOT, "cloud_topics_state.json")


def main():
    with open(BANK_PATH, encoding="utf-8") as f:
        bank = json.load(f)

    done_ids = []
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, encoding="utf-8") as f:
            done_ids = json.load(f).get("done_ids", [])

    pending = [t for t in bank if t["id"] not in done_ids]
    if not pending:
        # Cycle cleanly if all topics in bank were used
        done_ids = []
        pending = bank

    topic = pending[0]
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d_%H%M")
    out_dir = os.path.join(ROOT, "ready-to-upload", f"{stamp}_{topic['id']}")
    os.makedirs(out_dir, exist_ok=True)

    cfg_path = os.path.join(out_dir, "config.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(topic, f, ensure_ascii=False, indent=2)

    subprocess.run(
        [sys.executable, os.path.join(ROOT, "generate_short.py"), "--config", cfg_path, "--out-dir", out_dir],
        check=True,
    )

    short_mp4 = os.path.join(out_dir, "short.mp4")
    if os.environ.get("YT_REFRESH_TOKEN") and os.environ.get("YT_CLIENT_ID") and os.environ.get("YT_CLIENT_SECRET"):
        subprocess.run(
            [
                sys.executable, os.path.join(ROOT, "upload_youtube.py"),
                "--video", short_mp4,
                "--title", topic["yt_title"],
                "--description", topic["yt_description"],
                "--privacy", os.environ.get("YT_PRIVACY", "private"),
            ],
            check=True,
        )
    else:
        print("YT secrets not configured — saved short.mp4 as workflow artifact only.")

    done_ids.append(topic["id"])
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump({"done_ids": done_ids, "last_run": stamp}, f, indent=2)


if __name__ == "__main__":
    main()
