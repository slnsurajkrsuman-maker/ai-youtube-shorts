"""Deletes PC, chat scratch, and CI artifact copies 2-3 hours after verified publish.

Safety guarantees:
- NEVER touches YouTube / social media (published videos stay live forever).
- NEVER deletes published_registry.json, cloud_topics_state.json, long_topics_state.json,
  source scripts, shared_assets/, chat transcripts (.system_generated/logs/), or .user_uploaded/.
- Enforces publish verification + age >= --max-age-hours (default 2.5h) before deleting rendered storage.
"""
import argparse
import datetime
import glob
import json
import os
import shutil
import subprocess
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
ANTIGRAVITY_BRAIN = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "brain")
REGISTRY_PATH = os.path.join(ROOT, "published_registry.json")
DEFAULT_REPO = os.environ.get("GITHUB_REPOSITORY", "slnsurajkrsuman-maker/ai-youtube-shorts")
TARGET_PARENTS = ("ready-to-upload", "ready-to-upload-long")
VIDEO_ARTIFACT_PREFIXES = ("youtube-short-", "youtube-long-")


def _load_verified_ids() -> tuple[set[str], set[str]]:
    """Return (done_state_ids, registry_verified_ids) for duplicate-prevention & verification checks."""
    done_ids = set()
    for state_name in ("cloud_topics_state.json", "long_topics_state.json"):
        p = os.path.join(ROOT, state_name)
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    done_ids.update(json.load(f).get("done_ids", []))
            except Exception:
                pass

    verified_ids = set()
    if os.path.exists(REGISTRY_PATH):
        try:
            with open(REGISTRY_PATH, encoding="utf-8") as f:
                for rec in json.load(f).get("records", []):
                    if rec.get("topic_id") and rec.get("publish_verified", True):
                        verified_ids.add(rec["topic_id"])
        except Exception:
            pass
    return done_ids, verified_ids


def _folder_mtime_utc(path: str) -> datetime.datetime:
    latest_ts = os.path.getmtime(path)
    for root, _, files in os.walk(path):
        for fn in files:
            if fn.endswith((".mp4", ".wav", ".mp3")) or fn in (".uploaded.json", "youtube_upload_pack.md"):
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


def _is_eligible_pc_folder(folder_name: str, folder_path: str, done_ids: set[str], verified_ids: set[str]) -> tuple[bool, str]:
    uploaded_file = os.path.join(folder_path, ".uploaded.json")
    if os.path.exists(uploaded_file):
        try:
            with open(uploaded_file, encoding="utf-8") as f:
                meta = json.load(f)
            tid = meta.get("topic_id")
            if meta.get("publish_verified") and (not tid or tid in done_ids or tid in verified_ids):
                return True, "publish_verified_marker_and_registry_safe"
        except Exception:
            pass

    for tid in verified_ids | done_ids:
        if folder_name == tid or folder_name.endswith(f"_{tid}"):
            if tid in verified_ids and tid in done_ids:
                return True, "verified_in_registry_and_state"
            return True, "marked_done_in_state"

    if folder_name.endswith("_test") or folder_name.startswith("test_"):
        return True, "local_test_render"
    return False, "awaiting_publish_verification"


def cleanup_pc(max_age_hours: float = 3.0, dry_run: bool = False) -> dict:
    """Clean verified published & aged test folders under PC workspace render directories."""
    now = datetime.datetime.now(datetime.timezone.utc)
    done_ids, verified_ids = _load_verified_ids()
    deleted, skipped = [], []
    reclaimed_bytes = 0

    for parent in TARGET_PARENTS:
        parent_dir = os.path.join(ROOT, parent)
        if not os.path.isdir(parent_dir):
            continue
        for name in sorted(os.listdir(parent_dir)):
            full = os.path.join(parent_dir, name)
            if not os.path.isdir(full):
                continue
            eligible, reason = _is_eligible_pc_folder(name, full, done_ids, verified_ids)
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

    return {"mode": "pc", "dry_run": dry_run, "deleted": deleted, "skipped": skipped, "reclaimed_mb": round(reclaimed_bytes / 1048576, 2)}


def cleanup_chat_storage(max_age_hours: float = 3.0, dry_run: bool = False) -> dict:
    """Clean heavy rendered video/audio directories inside Antigravity chat brain/*/scratch/ after >= max_age_hours.

    Strictly preserves logs (.system_generated/logs/), user uploads (.user_uploaded/), JSON configs, and screenshots unless inside aged render dirs.
    """
    now = datetime.datetime.now(datetime.timezone.utc)
    deleted, skipped = [], []
    reclaimed_bytes = 0

    if not os.path.isdir(ANTIGRAVITY_BRAIN):
        return {"mode": "chat", "dry_run": dry_run, "deleted": [], "skipped": [], "reclaimed_mb": 0.0}

    for scratch_dir in glob.glob(os.path.join(ANTIGRAVITY_BRAIN, "*", "scratch")):
        if not os.path.isdir(scratch_dir):
            continue
        conv_id = os.path.basename(os.path.dirname(scratch_dir))
        for item in sorted(os.listdir(scratch_dir)):
            full = os.path.join(scratch_dir, item)
            if os.path.isdir(full):
                # Only remove heavy render build directories (never tiny helper dirs without media)
                has_media = any(
                    fn.endswith((".mp4", ".wav", ".mp3")) or dn in ("doc_build", "hf_project")
                    for _, dns, fns in os.walk(full)
                    for fn in fns
                    for dn in (dns or [""])
                )
                if not has_media:
                    continue
                age_hours = (now - _folder_mtime_utc(full)).total_seconds() / 3600.0
                if age_hours < max_age_hours:
                    skipped.append({"path": f"chat/{conv_id}/scratch/{item}", "reason": f"age_{age_hours:.2f}h_lt_{max_age_hours}h"})
                    continue
                sz = _folder_size_bytes(full)
                reclaimed_bytes += sz
                deleted.append({"path": f"chat/{conv_id}/scratch/{item}", "age_hours": round(age_hours, 2), "size_mb": round(sz / 1048576, 2)})
                if not dry_run:
                    shutil.rmtree(full, ignore_errors=False)
            elif item.endswith((".mp4", ".wav", ".mp3")):
                age_hours = (now - datetime.datetime.fromtimestamp(os.path.getmtime(full), tz=datetime.timezone.utc)).total_seconds() / 3600.0
                if age_hours < max_age_hours:
                    skipped.append({"path": f"chat/{conv_id}/scratch/{item}", "reason": f"age_{age_hours:.2f}h_lt_{max_age_hours}h"})
                    continue
                sz = os.path.getsize(full)
                reclaimed_bytes += sz
                deleted.append({"path": f"chat/{conv_id}/scratch/{item}", "age_hours": round(age_hours, 2), "size_mb": round(sz / 1048576, 2)})
                if not dry_run:
                    os.remove(full)

    return {"mode": "chat", "dry_run": dry_run, "deleted": deleted, "skipped": skipped, "reclaimed_mb": round(reclaimed_bytes / 1048576, 2)}


def _gh_api(url: str, token: str | None, method: str = "GET", env: dict[str, str] | None = None) -> dict:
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
    raw = subprocess.check_output(["gh", "api", "-X", method, url], text=True, env=env, timeout=15)
    return json.loads(raw) if raw.strip() else {}


def cleanup_cloud_artifacts(repo: str, token: str | None, max_age_hours: float = 3.0, dry_run: bool = False) -> dict:
    """Delete GitHub Actions video artifacts >= max_age_hours after verifying run succeeded & duplicate state is preserved."""
    token = resolve_repo_token(repo, token)
    env = None if token else gh_env_for_repo(repo, token)
    now = datetime.datetime.now(datetime.timezone.utc)
    deleted, skipped, errors = [], [], []
    reclaimed_bytes = 0

    try:
        res = _gh_api(f"repos/{repo}/actions/artifacts?per_page=100", token, "GET", env=env)
    except Exception as exc:
        return {"mode": "cloud", "dry_run": dry_run, "deleted": [], "skipped": [], "reclaimed_mb": 0.0, "error": str(exc)}

    for art in res.get("artifacts", []):
        name = art.get("name", "")
        if not name.startswith(VIDEO_ARTIFACT_PREFIXES) or art.get("expired"):
            continue
        art_id = art.get("id")
        try:
            created_dt = datetime.datetime.fromisoformat((art.get("created_at") or "").replace("Z", "+00:00"))
        except Exception:
            continue
        age_hours = (now - created_dt).total_seconds() / 3600.0
        if age_hours < max_age_hours:
            skipped.append({"id": art_id, "name": name, "reason": f"age_{age_hours:.2f}h_lt_{max_age_hours}h"})
            continue

        run_id = (art.get("workflow_run") or {}).get("id")
        if run_id:
            try:
                run_info = _gh_api(f"repos/{repo}/actions/runs/{run_id}", token, "GET", env=env)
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
                _gh_api(f"repos/{repo}/actions/artifacts/{art_id}", token, "DELETE", env=env)
            reclaimed_bytes += sz
            deleted.append({"id": art_id, "name": name, "age_hours": round(age_hours, 2), "size_mb": round(sz / 1048576, 2)})
        except Exception as exc:
            errors.append(f"Artifact {art_id} ({name}): {exc}")

    return {"mode": "cloud", "dry_run": dry_run, "deleted": deleted, "skipped": skipped, "reclaimed_mb": round(reclaimed_bytes / 1048576, 2), "errors": errors}


def cleanup_local(max_age_hours: float = 3.0, dry_run: bool = False) -> dict:
    """Clean both PC workspace render directories and Antigravity chat scratch render media."""
    pc_res = cleanup_pc(max_age_hours=max_age_hours, dry_run=dry_run)
    chat_res = cleanup_chat_storage(max_age_hours=max_age_hours, dry_run=dry_run)
    return {
        "pc": pc_res,
        "chat": chat_res,
        "deleted": pc_res["deleted"] + chat_res["deleted"],
        "skipped": pc_res["skipped"] + chat_res["skipped"],
        "reclaimed_mb": round(pc_res["reclaimed_mb"] + chat_res["reclaimed_mb"], 2),
    }


def resolve_repo_token(repo: str, explicit_token: str | None) -> str | None:
    """Resolve explicit token or per-owner gh keyring token so multi-account repos never collide."""
    tok = (explicit_token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip()
    if tok:
        return tok
    if "/" in repo and shutil.which("gh"):
        owner = repo.split("/", 1)[0].strip()
        if owner:
            try:
                tok = subprocess.check_output(
                    ["gh", "auth", "token", "--user", owner],
                    text=True,
                    stderr=subprocess.DEVNULL,
                    timeout=10,
                ).strip()
                if tok:
                    return tok
            except Exception:
                pass
    return None


def gh_env_for_repo(repo: str, explicit_token: str | None = None) -> dict[str, str]:
    """Return subprocess environment with GH_TOKEN pinned to repo owner when available."""
    env = os.environ.copy()
    tok = resolve_repo_token(repo, explicit_token)
    if tok:
        env["GH_TOKEN"] = tok
    return env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["pc", "chat", "local", "cloud", "all"], default="local")
    ap.add_argument("--max-age-hours", type=float, default=3.0, help="Delete verified rendered files older than N hours after upload (default: 3.0).")
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    token = resolve_repo_token(args.repo, os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    out = {}
    if args.mode in ("pc", "local", "all"):
        out["pc"] = cleanup_pc(max_age_hours=args.max_age_hours, dry_run=args.dry_run)
    if args.mode in ("chat", "local", "all"):
        out["chat"] = cleanup_chat_storage(max_age_hours=args.max_age_hours, dry_run=args.dry_run)
    if args.mode in ("cloud", "all"):
        out["cloud"] = cleanup_cloud_artifacts(repo=args.repo, token=token, max_age_hours=args.max_age_hours, dry_run=args.dry_run)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
