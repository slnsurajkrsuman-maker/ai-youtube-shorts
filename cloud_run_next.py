"""Selects the next unposted topic from a topic bank JSON, renders either a Short or Long video,
and automatically uploads directly to YouTube as Public if YT_REFRESH_TOKEN is configured.
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="short", choices=["short", "long"])
    ap.add_argument("--bank", default=os.path.join(ROOT, "cloud_topics_bank.json"))
    ap.add_argument("--state", default=os.path.join(ROOT, "cloud_topics_state.json"))
    args = ap.parse_args()

    with open(args.bank, encoding="utf-8") as f:
        bank = json.load(f)

    done_ids = []
    if os.path.exists(args.state):
        with open(args.state, encoding="utf-8") as f:
            done_ids = json.load(f).get("done_ids", [])

    pending = [t for t in bank if t["id"] not in done_ids]
    if not pending:
        done_ids = []
        pending = bank

    topic = pending[0]
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d_%H%M")
    folder = "ready-to-upload-long" if args.mode == "long" else "ready-to-upload"
    out_dir = os.path.join(ROOT, folder, f"{stamp}_{topic['id']}")
    os.makedirs(out_dir, exist_ok=True)

    cfg_path = os.path.join(out_dir, "config.json")
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(topic, f, ensure_ascii=False, indent=2)

    generator = "generate_long.py" if args.mode == "long" else "generate_short.py"
    out_name = "long_video.mp4" if args.mode == "long" else "short.mp4"
    subprocess.run(
        [sys.executable, os.path.join(ROOT, generator), "--config", cfg_path, "--out-dir", out_dir],
        check=True,
    )

    video_mp4 = os.path.join(out_dir, out_name)
    resolved_path = os.path.join(out_dir, "resolved_metadata.json")
    if os.path.exists(resolved_path):
        with open(resolved_path, encoding="utf-8") as f:
            meta = json.load(f)
    else:
        meta = {
            "title": topic["yt_title"],
            "description": topic["yt_description"],
            "tags": topic.get("yt_tags", ["science", "dark science", "unsolvedscience"]),
            "category_id": str(topic.get("category_id", "28")),
            "lang": topic.get("lang", "en"),
        }

    if os.environ.get("YT_REFRESH_TOKEN") and os.environ.get("YT_CLIENT_ID") and os.environ.get("YT_CLIENT_SECRET"):
        tags = ",".join(meta.get("tags", ["science", "dark science", "unsolvedscience"]))
        cmd = [
            sys.executable, os.path.join(ROOT, "upload_youtube.py"),
            "--video", video_mp4,
            "--title", meta["title"],
            "--description", meta["description"],
            "--tags", tags,
            "--category-id", str(meta.get("category_id", "28")),
            "--language", meta.get("lang", "en"),
            "--privacy", (os.environ.get("YT_PRIVACY") or "public").strip() or "public",
        ]
        if meta.get("thumbnail_path") and os.path.exists(meta["thumbnail_path"]):
            cmd.extend(["--thumbnail", meta["thumbnail_path"]])
        subprocess.run(cmd, check=True)
        with open(os.path.join(out_dir, ".uploaded.json"), "w", encoding="utf-8") as uf:
            json.dump(
                {
                    "topic_id": topic["id"],
                    "mode": args.mode,
                    "title": meta["title"],
                    "privacy": (os.environ.get("YT_PRIVACY") or "public").strip() or "public",
                    "uploaded_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                },
                uf,
                indent=2,
            )
    else:
        print(f"YT secrets not configured — saved {out_name} as workflow artifact only.")

    done_ids.append(topic["id"])
    with open(args.state, "w", encoding="utf-8") as f:
        json.dump({"done_ids": done_ids, "last_run": stamp}, f, indent=2)


if __name__ == "__main__":
    main()
