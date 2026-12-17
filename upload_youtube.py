"""Free YouTube Data API v3 Shorts uploader (no paid Zapier/cloud tools required).

Usage:
  1) Local one-time auth helper (prints refresh token for GitHub Secrets):
       python upload_youtube.py --auth-only --client-secrets client_secret.json
  2) Upload a video (defaults to privacyStatus='private' for Feb 2027 review safety):
       python upload_youtube.py --video ready-to-upload/.../short.mp4 --title "..." --description "..."
"""
import argparse
import json
import os
import sys

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_credentials(client_secrets: str | None = None):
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

    if not client_secrets or not os.path.exists(client_secrets):
        sys.exit(
            "Missing YouTube credentials. Set YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN "
            "or pass --client-secrets client_secret.json"
        )

    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(client_secrets, SCOPES)
    creds = flow.run_local_server(port=0)
    print("\n=== SAVE THESE TO GITHUB SECRETS ===")
    print(f"YT_CLIENT_ID={creds.client_id}")
    print(f"YT_CLIENT_SECRET={creds.client_secret}")
    print(f"YT_REFRESH_TOKEN={creds.refresh_token}")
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
):
    from googleapiclient.discovery import build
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
        },
    }
    media = MediaFileUpload(video_path, mimetype="video/mp4", chunksize=4 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress() * 100)}%")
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
    ap.add_argument("--video")
    ap.add_argument("--title", default="Unsolved Science Video")
    ap.add_argument("--description", default="#science #unsolvedscience #facts")
    ap.add_argument("--tags", default="science,dark science,human body facts,science mysteries")
    ap.add_argument("--category-id", default="28")
    ap.add_argument("--language", default="en")
    ap.add_argument("--thumbnail", default=None)
    ap.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    args = ap.parse_args()

    creds = get_credentials(args.client_secrets)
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
    )


if __name__ == "__main__":
    main()
