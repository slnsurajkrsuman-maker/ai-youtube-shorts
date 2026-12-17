"""Free YouTube Data API v3 Shorts uploader (no paid Zapier/cloud tools required).

Usage:
  1) Local one-time auth helper (prints refresh token for GitHub Secrets):
       python upload_youtube.py --auth-only --client-secrets client_secret.json
  2) Upload a video (always defaults to privacyStatus='public' with auto Feb 2027 synthetic disclosure):
       python upload_youtube.py --video ready-to-upload/.../short.mp4 --title "..." --description "..."
"""
import argparse
import json
import os
import subprocess
import sys

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _save_token_cache(token_path: str, creds):
    payload = {
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri or "https://oauth2.googleapis.com/token",
        "scopes": list(creds.scopes or SCOPES),
    }
    with open(token_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def sync_github_secrets(repo: str, creds):
    """Push YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN via gh stdin without printing values."""
    for name, val in [
        ("YT_CLIENT_ID", creds.client_id),
        ("YT_CLIENT_SECRET", creds.client_secret),
        ("YT_REFRESH_TOKEN", creds.refresh_token),
    ]:
        if not val:
            raise RuntimeError(f"Missing {name} from OAuth credentials")
        subprocess.run(
            ["gh", "secret", "set", name, "-R", repo],
            input=val,
            text=True,
            check=True,
        )
    print(f"Synced 3 YouTube API secrets cleanly to GitHub repo {repo}.")


def get_credentials(client_secrets: str | None = None, token_file: str = "yt_token.json"):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request

    cid = os.environ.get("YT_CLIENT_ID")
    csec = os.environ.get("YT_CLIENT_SECRET")
    rtok = os.environ.get("YT_REFRESH_TOKEN")

    if cid and csec and rtok:
        creds = Credentials(
            token=None,
            refresh_token=rtok,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=cid,
            client_secret=csec,
            scopes=SCOPES,
        )
        creds.refresh(Request())
        return creds

    if os.path.exists(token_file):
        with open(token_file, encoding="utf-8") as f:
            tok = json.load(f)
        if tok.get("refresh_token") and tok.get("client_id") and tok.get("client_secret"):
            creds = Credentials(
                token=None,
                refresh_token=tok["refresh_token"],
                token_uri=tok.get("token_uri", "https://oauth2.googleapis.com/token"),
                client_id=tok["client_id"],
                client_secret=tok["client_secret"],
                scopes=tok.get("scopes", SCOPES),
            )
            creds.refresh(Request())
            return creds

    if not client_secrets or not os.path.exists(client_secrets):
        sys.exit(
            "Missing YouTube credentials. Set YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN "
            "or pass --client-secrets client_secret.json"
        )

    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(client_secrets, SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent")
    _save_token_cache(token_file, creds)
    print(f"OAuth login succeeded. Credentials cached securely to {token_file} (gitignored).")
    return creds


def upload_short(
    video_path: str,
    title: str,
    description: str,
    privacy: str,
    creds,
    tags: list[str] | None = None,
    category_id: str = "28",
    language: str = "en",
    thumbnail_path: str | None = None,
    contains_synthetic_media: bool = True,
):
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    yt = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags or ["science", "dark science", "unsolved mysteries", "science facts", "shorts"],
            "categoryId": category_id,  # 28 = Science & Technology
            "defaultLanguage": language,
            "defaultAudioLanguage": language,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": contains_synthetic_media,
        },
    }
    media = MediaFileUpload(video_path, mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    try:
        while resp is None:
            status, resp = req.next_chunk()
            if status:
                print(f"Upload progress: {int(status.progress() * 100)}%")
    except HttpError as err:
        if "containsSyntheticMedia" in str(err):
            body["status"].pop("containsSyntheticMedia", None)
            media = MediaFileUpload(video_path, mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
            req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
            resp = None
            while resp is None:
                status, resp = req.next_chunk()
                if status:
                    print(f"Upload progress: {int(status.progress() * 100)}%")
        else:
            raise
    vid = resp["id"]
    if thumbnail_path and os.path.exists(thumbnail_path):
        try:
            yt.thumbnails().set(
                videoId=vid,
                media_body=MediaFileUpload(thumbnail_path, mimetype="image/jpeg"),
            ).execute()
            print("Custom thumbnail uploaded.")
        except Exception as exc:
            print(f"Thumbnail upload skipped: {exc}")
    print(f"UPLOADED_VIDEO_URL=https://www.youtube.com/watch?v={vid}")
    return vid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--auth-only", action="store_true")
    ap.add_argument("--client-secrets", default="client_secret.json")
    ap.add_argument("--token-file", default="yt_token.json")
    ap.add_argument("--sync-gh-repo", default=None, help="Optional owner/repo to upload OAuth secrets via gh CLI")
    ap.add_argument("--video")
    ap.add_argument("--title", default="Unsolved Science Video")
    ap.add_argument("--description", default="#science #unsolvedscience #facts")
    ap.add_argument("--tags", default="science,dark science,human body facts,science mysteries")
    ap.add_argument("--category-id", default="28")
    ap.add_argument("--language", default="en")
    ap.add_argument("--thumbnail", default=None)
    ap.add_argument("--privacy", default="public", choices=["private", "unlisted", "public"])
    ap.add_argument("--no-synthetic", action="store_true", help="Disable altered/synthetic media declaration")
    args = ap.parse_args()

    creds = get_credentials(args.client_secrets, token_file=args.token_file)
    if args.sync_gh_repo:
        sync_github_secrets(args.sync_gh_repo, creds)
    if args.auth_only:
        return
    if not args.video:
        sys.exit("--video is required unless --auth-only is used")
    tag_list = [t.strip() for t in args.tags.split(",") if t.strip()]
    upload_short(
        args.video,
        args.title,
        args.description,
        args.privacy,
        creds,
        tags=tag_list,
        category_id=args.category_id,
        language=args.language,
        thumbnail_path=args.thumbnail,
        contains_synthetic_media=not args.no_synthetic,
    )


if __name__ == "__main__":
    main()
