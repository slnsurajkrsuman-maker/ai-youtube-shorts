"""Deletes local & CI storage copies 2-3 hours after YouTube publish.

Safety guarantees:
- NEVER touches YouTube / social media (videos remain published & live on YouTube).
- NEVER deletes source code, scripts, shared_assets/, progress_reports/, or JSON banks.
- Only removes rendered build folders inside ready-to-upload/ and ready-to-upload-long/
  (after confirming published status or test-render prefix + age >= --max-age-hours, default 2.5h),
  and GitHub Actions downloadable video artifacts (youtube-short-* / youtube-long-*) whose
  workflow run succeeded and age >= --max-age-hours.
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REPO = os.environ.get("GITHUB_REPOSITORY", "slnsurajkrsuman-maker/ai-youtube-shorts")
TARGET_PARENTS = ("ready-to-upload", "ready-to-upload-long")
VIDEO_ARTIFACT_PREFIXES = ("youtube-short-", "youtube-long-")


def _load_done_ids() -> set[str]:
    done = set()
    for state_name in ("cloud_topics_state.json", "long_topics_state.json"):
        p = os.path.join(ROOT, state_name)
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    done.update(json.load(f).get("done_ids", []))
            except Exception:
                pass
    return done


def _folder_mtime_utc(path: str) -> datetime.datetime:
    latest_ts = os.path.getmtime(path)
    for root, _, files in os.walk(path):
        for fn in files:
            if fn.endswith(".mp4") or fn in (".uploaded.json", "youtube_upload_pack.md"):
                try:
                    latest_ts = max(latest_ts, os.path.getmtime(os.path.join(root, fn)))
                except OSError:
                    pass
    return datetime.datetime.fromtimestamp(latest_ts, tz=datetime.timezone.utc)


def _folder_size_bytes(path: str) -> int:
    total = 0
    for root, _, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return total


def _is_eligible_local_folder(folder_name: str, folder_path: str, done_ids: set[str]) -> tuple[bool, str]:
    if os.path.exists(os.path.join(folder_path, ".uploaded.json")):
        return True, "uploaded_marker"
    if any(folder_name.endswith(f"_{tid}") or folder_name == tid for tid in done_ids):
        return True, "marked_done_in_state"
    if folder_name.endswith("_test") or folder_name.startswith("test_"):
        return True, "local_test_render"
    return False, "unverified_publish"


def cleanup_local(max_age_hours: float = 2.5, dry_run: bool = False) -> dict:
    """Delete published or test local render folders older than max_age_hours."""
    now = datetime.datetime.now(datetime.timezone.utc)
    done_ids = _load_done_ids()
    deleted = []
    skipped = []
    reclaimed_bytes = 0

    for parent in TARGET_PARENTS:
        parent_dir = os.path.join(ROOT, parent)
        if not os.path.isdir(parent_dir):
            continue
        for name in sorted(os.listdir(parent_dir)):
            full = os.path.join(parent_dir, name)
            if not os.path.isdir(full):
                continue
            eligible, reason = _is_eligible_local_folder(name, full, done_ids)
            if not eligible:
                skipped.append({"path": f"{parent}/{name}", "reason": reason})
                continue
            age_hours = (now - _folder_mtime_utc(full)).total_seconds() / 3600.0
            if age_hours < max_age_hours:
                skipped.append({"path": f"{parent}/{name}", "reason": f"age_{age_hours:.2f}h_lt_{max_age_hours}h"})
                continue
            sz = _folder_size_bytes(full)
            reclaimed_bytes += sz
            deleted.append({"path": f"{parent}/{name}", "age_hours": round(age_hours, 2), "size_mb": round(sz / 1048576, 2), "reason": reason})
            if not dry_run:
                shutil.rmtree(full, ignore_errors=False)

    return {
        "mode": "local",
        "dry_run": dry_run,
        "deleted": deleted,
        "skipped": skipped,
        "reclaimed_mb": round(reclaimed_bytes / 1048576, 2),
    }


def _gh_api(url: str, token: str | None, method: str = "GET") -> dict:
    if token:
        req = urllib.request.Request(
            f"https://api.github.com/{url}",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "unsolvedscience-cleanup/1.0",
            },
            method=method,
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw.strip() else {}
    raw = subprocess.check_output(["gh", "api", "-X", method, url], text=True, timeout=15)
    return json.loads(raw) if raw.strip() else {}


def cleanup_cloud_artifacts(repo: str, token: str | None, max_age_hours: float = 2.5, dry_run: bool = False) -> dict:
    """Delete redundant GitHub Actions video artifacts older than max_age_hours after successful runs."""
    now = datetime.datetime.now(datetime.timezone.utc)
    deleted = []
    skipped = []
    reclaimed_bytes = 0
    errors = []

    try:
        res = _gh_api(f"repos/{repo}/actions/artifacts?per_page=100", token, "GET")
    except Exception as exc:
        return {"mode": "cloud", "dry_run": dry_run, "deleted": [], "skipped": [], "reclaimed_mb": 0.0, "error": str(exc)}

    for art in res.get("artifacts", []):
        name = art.get("name", "")
        if not name.startswith(VIDEO_ARTIFACT_PREFIXES):
            continue
        if art.get("expired"):
            continue
        art_id = art.get("id")
        created_str = art.get("created_at") or ""
        try:
            created_dt = datetime.datetime.fromisoformat(created_str.replace("Z", "+00:00"))
        except Exception:
            continue
        age_hours = (now - created_dt).total_seconds() / 3600.0
        if age_hours < max_age_hours:
            skipped.append({"id": art_id, "name": name, "reason": f"age_{age_hours:.2f}h_lt_{max_age_hours}h"})
            continue

        # Only delete artifact if the producing workflow run succeeded cleanly
        run_id = (art.get("workflow_run") or {}).get("id")
        if run_id:
            try:
                run_info = _gh_api(f"repos/{repo}/actions/runs/{run_id}", token, "GET")
                conc = (run_info.get("conclusion") or "").lower()
                if conc != "success":
                    skipped.append({"id": art_id, "name": name, "reason": f"run_{run_id}_conclusion_{conc}"})
                    continue
            except Exception as exc:
                skipped.append({"id": art_id, "name": name, "reason": f"run_lookup_err_{exc}"})
                continue

        sz = int(art.get("size_in_bytes") or 0)
        try:
            if not dry_run:
                _gh_api(f"repos/{repo}/actions/artifacts/{art_id}", token, "DELETE")
            reclaimed_bytes += sz
            deleted.append({"id": art_id, "name": name, "age_hours": round(age_hours, 2), "size_mb": round(sz / 1048576, 2)})
        except Exception as exc:
            errors.append(f"Artifact {art_id} ({name}): {exc}")

    return {
        "mode": "cloud",
        "dry_run": dry_run,
        "deleted": deleted,
        "skipped": skipped,
        "reclaimed_mb": round(reclaimed_bytes / 1048576, 2),
        "errors": errors,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["local", "cloud", "all"], default="local")
    ap.add_argument("--max-age-hours", type=float, default=2.5, help="Delete rendered files older than N hours (2-3h default: 2.5).")
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    out = {}
    if args.mode in ("local", "all"):
        out["local"] = cleanup_local(max_age_hours=args.max_age_hours, dry_run=args.dry_run)
    if args.mode in ("cloud", "all"):
        out["cloud"] = cleanup_cloud_artifacts(repo=args.repo, token=token, max_age_hours=args.max_age_hours, dry_run=args.dry_run)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
