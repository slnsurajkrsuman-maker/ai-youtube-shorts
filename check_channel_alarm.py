"""Channel progress reporter and failure alarm monitor for @UnsolvedScience_Suraj.

Supports two execution modes:
1. --mode cloud-report: Runs inside GitHub Actions (using GITHUB_TOKEN) to inspect
   recent workflow runs, open failure issues, YouTube public RSS, and topic queues;
   writes progress_reports/YYYY-MM-DD.md + latest_status.md, and opens a GitHub
   [FAILURE ALERT] Issue if any workflow failed or a queue needs attention.
2. --mode local-alarm: Runs on Windows / Antigravity scheduled automation (2:30 PM IST)
   to summarize today's progress, verify workflow health, and play a Windows sound
   + desktop notification alarm when any failure or alert is detected.
"""
import argparse
import ctypes
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
DEFAULT_REPO = os.environ.get("GITHUB_REPOSITORY", "slnsurajkrsuman-maker/ai-youtube-shorts")
CHANNEL_ID = "UCBtsvnUdmNA2JZHCq5Fhy5Q"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def ist_now() -> datetime.datetime:
    """Return current timezone-aware timestamp in Asia/Kolkata (IST)."""
    return datetime.datetime.now(IST)


def _http_json(url: str, token: str | None = None, method: str = "GET", payload: dict | None = None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "unsolvedscience-monitor/1.0",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=12) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw.strip() else {}


def _parse_gh_cli_issues(raw_json: str, rest_format: bool = False) -> list[dict]:
    items = json.loads(raw_json) if raw_json.strip() else []
    if rest_format:
        return [
            {
                "number": i.get("number"),
                "title": i.get("title"),
                "html_url": i.get("html_url"),
                "created_at": i.get("created_at"),
            }
            for i in items
            if "pull_request" not in i
        ]
    return [
        {
            "number": i.get("number"),
            "title": i.get("title"),
            "html_url": i.get("url"),
            "created_at": i.get("createdAt"),
        }
        for i in items
    ]


def fetch_github_status(repo: str, token: str | None) -> tuple[list[dict], list[dict], str | None]:
    """Fetch recent GitHub Actions runs and open failure-alert issues."""
    if token:
        try:
            runs_res = _http_json(f"https://api.github.com/repos/{repo}/actions/runs?per_page=15", token)
            runs = runs_res.get("workflow_runs", [])
        except Exception as exc:
            return [], [], f"GitHub REST API check failed: {exc}"
        try:
            issues_res = _http_json(f"https://api.github.com/repos/{repo}/issues?state=open&per_page=15", token)
            issues = [i for i in issues_res if "pull_request" not in i]
            return runs, issues, None
        except urllib.error.HTTPError as exc:
            if exc.code == 410:
                return runs, [], None
            return runs, [], f"GitHub REST issues check failed: {exc}"
        except Exception as exc:
            return runs, [], f"GitHub REST issues check failed: {exc}"

    try:
        from cleanup_published_storage import gh_env_for_repo
        env = gh_env_for_repo(repo, token)
    except Exception:
        env = os.environ.copy()

    try:
        runs_raw = subprocess.check_output(
            [
                "gh", "run", "list", "--repo", repo, "--limit", "15",
                "--json", "databaseId,workflowName,status,conclusion,createdAt,url,event",
            ],
            text=True,
            env=env,
            timeout=15,
        )
        runs = [
            {
                "id": r.get("databaseId"),
                "name": r.get("workflowName"),
                "status": r.get("status"),
                "conclusion": r.get("conclusion"),
                "created_at": r.get("createdAt"),
                "html_url": r.get("url"),
                "event": r.get("event"),
            }
            for r in json.loads(runs_raw)
        ]
    except Exception as exc:
        return [], [], f"Local gh CLI check unavailable: {exc}"

    try:
        issues_raw = subprocess.check_output(
            [
                "gh", "issue", "list", "--repo", repo, "--state", "open",
                "--limit", "15", "--json", "number,title,url,createdAt",
            ],
            text=True,
            env=env,
            stderr=subprocess.DEVNULL,
            timeout=15,
        )
        return runs, _parse_gh_cli_issues(issues_raw, rest_format=False), None
    except Exception:
        try:
            rest_issues_raw = subprocess.check_output(
                ["gh", "api", f"repos/{repo}/issues?state=open&per_page=15"],
                text=True,
                env=env,
                stderr=subprocess.PIPE,
                timeout=15,
            )
            return runs, _parse_gh_cli_issues(rest_issues_raw, rest_format=True), None
        except Exception as exc:
            return runs, [], f"Local gh issues check unavailable: {exc}"


def fetch_youtube_rss(channel_id: str) -> tuple[list[dict], str | None]:
    """Fetch public YouTube feed entries to confirm recent public uploads."""
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
        entries = []
        for entry in root.findall("a:entry", ns)[:8]:
            vid_el = entry.find("yt:videoId", ns)
            title_el = entry.find("a:title", ns)
            pub_el = entry.find("a:published", ns)
            entries.append({
                "video_id": vid_el.text if vid_el is not None else "",
                "title": title_el.text if title_el is not None else "",
                "published": pub_el.text if pub_el is not None else "",
            })
        return entries, None
    except Exception as exc:
        return [], f"YouTube RSS fetch error: {exc}"


def inspect_local_queues() -> dict:
    """Inspect local bank/state JSONs and audience retention gate metrics."""
    def _load(name: str, default):
        path = os.path.join(ROOT, name)
        if not os.path.exists(path):
            return default
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    cb = _load("cloud_topics_bank.json", [])
    cs = _load("cloud_topics_state.json", {"done_ids": []})
    lb = _load("long_topics_bank.json", [])
    ls = _load("long_topics_state.json", {"done_ids": []})
    metrics = _load("audience_metrics.json", {})
    registry = _load("published_registry.json", {"records": []})

    done_s = set(cs.get("done_ids", []))
    done_l = set(ls.get("done_ids", []))
    for rec in registry.get("records", []):
        tid = rec.get("topic_id")
        if not tid:
            continue
        if rec.get("mode") == "long":
            done_l.add(tid)
        elif rec.get("mode") == "short":
            done_s.add(tid)
    rem_s = [x for x in cb if x.get("id") not in done_s]
    rem_l = [x for x in lb if x.get("id") not in done_l]

    obs = metrics.get("observed_metrics", {})
    rules = metrics.get("boost_rules", {})
    ret = float(obs.get("shorts_feed_avg_view_pct", 0.0))
    eng = float(obs.get("engagement_rate_pct", 0.0))
    min_ret = float(rules.get("min_shorts_avg_view_pct", 70.0))
    min_eng = float(rules.get("min_engagement_rate_pct", 4.0))
    slot3_unlocked = (ret >= min_ret and eng >= min_eng)

    return {
        "shorts_done": len(done_s),
        "shorts_remaining": len(rem_s),
        "next_short_id": rem_s[0]["id"] if rem_s else None,
        "next_short_title": rem_s[0].get("yt_title") if rem_s else None,
        "longs_done": len(done_l),
        "longs_remaining": len(rem_l),
        "next_long_id": rem_l[0]["id"] if rem_l else None,
        "next_long_title": rem_l[0].get("yt_title") if rem_l else None,
        "shorts_retention_pct": ret,
        "min_retention_gate_pct": min_ret,
        "engagement_pct": eng,
        "slot3_unlocked": slot3_unlocked,
        "last_short_run": cs.get("last_run"),
        "last_long_run": ls.get("last_run"),
    }


def open_failure_issue(repo: str, token: str | None, title: str, body: str) -> str | None:
    """Create a GitHub issue on failure if an identical open title does not exist."""
    if not token:
        return None
    try:
        existing = _http_json(f"https://api.github.com/repos/{repo}/issues?state=open&per_page=20", token)
        if any(i.get("title") == title for i in existing):
            return "Existing open failure issue already tracks this alert."
        res = _http_json(
            f"https://api.github.com/repos/{repo}/issues",
            token=token,
            method="POST",
            payload={"title": title, "body": body},
        )
        return res.get("html_url")
    except Exception as exc:
        return f"Failed creating GitHub issue: {exc}"


_ALERT_TITLE_TO_WORKFLOW = (
    ("Daily Shorts workflow failed", "Daily YouTube Shorts Cloud Automation"),
    ("Alternate Long workflow failed", "Alternate-Day Long Science Video Automation"),
    ("Storage Cleanup workflow failed", "Auto-Clean Published Storage (3h Retention)"),
    ("Daily Progress Monitor failed", "Daily Progress Report & Failure Alarm"),
)


def _parse_iso_utc(ts_str: str) -> datetime.datetime | None:
    if not ts_str:
        return None
    try:
        return datetime.datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
    except Exception:
        return None


def _superseded_issue_reason(
    issue: dict,
    superseded_runs: dict[str, tuple[str, int]],
    wf_latest_pass: dict[str, tuple[datetime.datetime, int]],
) -> str | None:
    """Return resolution reason if an open failure issue belongs to an already-resolved workflow."""
    title = issue.get("title") or ""
    m = re.search(r"\brun\s+(\d+)\b", title, re.IGNORECASE)
    if m and m.group(1) in superseded_runs:
        wf_name, pass_id = superseded_runs[m.group(1)]
        return f"run {m.group(1)} superseded by passing {wf_name} run {pass_id}"

    issue_dt = _parse_iso_utc(issue.get("created_at") or "")
    for title_frag, wf_name in _ALERT_TITLE_TO_WORKFLOW:
        if title_frag.lower() in title.lower() and wf_name in wf_latest_pass:
            pass_dt, pass_id = wf_latest_pass[wf_name]
            if issue_dt is None or issue_dt <= pass_dt:
                return f"resolved by newer passing {wf_name} run {pass_id}"
    return None


def close_superseded_issues(repo: str, token: str | None, superseded_issues: list[dict]) -> list[str]:
    """Auto-close open failure issues whose workflow has already succeeded since the alert."""
    if not token or not superseded_issues:
        return []
    closed = []
    for entry in superseded_issues:
        iss = entry["issue"]
        num = iss.get("number")
        if not num:
            continue
        reason = entry["reason"]
        try:
            _http_json(
                f"https://api.github.com/repos/{repo}/issues/{num}/comments",
                token=token,
                method="POST",
                payload={"body": f"Auto-closing superseded failure alert ({reason})."},
            )
            _http_json(
                f"https://api.github.com/repos/{repo}/issues/{num}",
                token=token,
                method="PATCH",
                payload={"state": "closed"},
            )
            closed.append(f"#{num}")
        except Exception:
            pass
    return closed


def evaluate_report(repo: str, token: str | None, now_ist: datetime.datetime, test_alarm: bool = False) -> dict:
    """Build complete status evaluation dictionary and alarm list."""
    runs, open_issues, gh_err = fetch_github_status(repo, token)
    rss_entries, rss_err = fetch_youtube_rss(CHANNEL_ID)
    q = inspect_local_queues()

    alerts = []
    warnings = []

    if test_alarm:
        alerts.append("TEST ALARM triggered via --test-alarm flag.")

    if gh_err:
        warnings.append(gh_err)
    if rss_err:
        warnings.append(rss_err)

    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=26)
    failed_runs = []
    recent_runs = []
    completed_by_wf: dict[str, list[tuple[datetime.datetime, dict]]] = {}
    for r in runs:
        dt = _parse_iso_utc(r.get("created_at") or "")
        if dt and dt >= cutoff:
            recent_runs.append(r)
            conc = (r.get("conclusion") or "").lower()
            if conc:
                completed_by_wf.setdefault(r.get("name") or "workflow", []).append((dt, r))

    superseded_runs: dict[str, tuple[str, int]] = {}
    wf_latest_pass: dict[str, tuple[datetime.datetime, int]] = {}
    for wf_name, items in completed_by_wf.items():
        items.sort(key=lambda pair: pair[0], reverse=True)
        latest_dt, latest_run = items[0]
        latest_conc = (latest_run.get("conclusion") or "").lower()
        if latest_conc in {"failure", "timed_out", "startup_failure", "action_required"}:
            failed_runs.append(latest_run)
        else:
            if latest_conc == "success":
                wf_latest_pass[wf_name] = (latest_dt, latest_run.get("id"))
            for _, older in items[1:]:
                if (older.get("conclusion") or "").lower() in {"failure", "timed_out", "startup_failure", "action_required"}:
                    superseded_runs[str(older.get("id"))] = (wf_name, latest_run.get("id"))
                    warnings.append(
                        f"Resolved earlier failure superseded by newer success ({wf_name} run {older.get('id')} -> {latest_run.get('id')})."
                    )

    for fr in failed_runs:
        alerts.append(
            f"Workflow failed: {fr.get('name')} (run {fr.get('id')}, conclusion={fr.get('conclusion')}) -> {fr.get('html_url')}"
        )

    superseded_issues = []
    for iss in open_issues:
        title = iss.get("title") or ""
        if "FAILURE" in title.upper() or "ALERT" in title.upper():
            reason = _superseded_issue_reason(iss, superseded_runs, wf_latest_pass)
            if reason:
                superseded_issues.append({"issue": iss, "reason": reason})
                warnings.append(f"Superseded open GitHub alert #{iss.get('number')}: {title} ({reason}).")
            else:
                alerts.append(f"Open GitHub alert #{iss.get('number')}: {title} ({iss.get('html_url')})")

    # Watchdog for Google OAuth 7-day Testing token expiry & live refresh health
    meta_path = os.path.join(ROOT, "token_meta.json")
    if os.path.exists(meta_path):
        try:
            tm = json.load(open(meta_path, encoding="utf-8"))
            if tm.get("mode", "testing_7day").startswith("testing"):
                ref_dt = datetime.datetime.fromisoformat(tm["oauth_last_refreshed_utc"].replace("Z", "+00:00"))
                age_days = (datetime.datetime.now(datetime.timezone.utc) - ref_dt).total_seconds() / 86400.0
                warn_days = float(tm.get("warn_after_days", 5.0))
                exp_days = float(tm.get("expires_after_days", 7.0))
                if age_days >= warn_days:
                    alerts.append(
                        f"YouTube OAuth Testing token is {age_days:.1f}/{exp_days:.0f} days old — renew BEFORE Day 7: `{tm.get('renew_command', '')}`"
                    )
        except Exception as exc:
            warnings.append(f"token_meta.json check error: {exc}")

    if os.environ.get("YT_REFRESH_TOKEN") or os.path.exists(os.path.join(ROOT, "yt_token.json")):
        try:
            import upload_youtube as UY
            creds = UY.get_credentials(token_file=os.path.join(ROOT, "yt_token.json"))
            if not (creds and creds.token):
                alerts.append("YouTube OAuth token failed refresh — renew YT_REFRESH_TOKEN immediately.")
        except Exception as exc:
            msg = str(exc)
            if "not allowed by policy" in msg.lower() or "getaddrinfo" in msg.lower():
                warnings.append(f"OAuth live ping skipped in offline sandbox ({msg}).")
            else:
                alerts.append(f"YouTube OAuth token refresh FAILED: {msg}")

    if q["shorts_remaining"] == 0:
        alerts.append("Shorts topic queue is EMPTY (`cloud_topics_bank.json`). Add new topics immediately.")
    elif q["shorts_remaining"] <= 2:
        warnings.append(f"Low Shorts queue: only {q['shorts_remaining']} remaining (`next: {q['next_short_id']}`).")

    if q["longs_remaining"] == 0:
        alerts.append("Long documentary topic queue is EMPTY (`long_topics_bank.json`). Add new topics immediately.")
    elif q["longs_remaining"] <= 1:
        warnings.append(f"Low Long video queue: only {q['longs_remaining']} remaining (`next: {q['next_long_id']}`).")

    today_ist = now_ist.date()
    today_shorts_runs = []
    for r in recent_runs:
        if "Shorts" in (r.get("name") or ""):
            try:
                dt_ist = datetime.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).astimezone(IST)
                if dt_ist.date() == today_ist and (r.get("conclusion") or "").lower() == "success":
                    today_shorts_runs.append(r)
            except Exception:
                pass

    status = "ALERT" if alerts else ("WARN" if warnings else "OK")
    return {
        "timestamp_ist": now_ist.strftime("%Y-%m-%d %H:%M IST"),
        "repo": repo,
        "status": status,
        "alerts": alerts,
        "warnings": warnings,
        "failed_runs": failed_runs,
        "recent_runs": recent_runs[:8],
        "today_shorts_completed": len(today_shorts_runs),
        "rss_entries": rss_entries[:5],
        "queue": q,
        "superseded_issues": superseded_issues,
    }


def format_markdown(report: dict) -> str:
    """Format daily status dictionary into clean Markdown report."""
    q = report["queue"]
    lines = [
        f"# `@UnsolvedScience_Suraj` Daily Progress & Alarm Report",
        f"- **Checked:** {report['timestamp_ist']}",
        f"- **Overall Status:** **{report['status']}**",
        f"- **Adaptive Shorts Mode:** `{'3/day UNLOCKED' if q['slot3_unlocked'] else '2/day HOLD'}` "
        f"(Shorts retention `{q['shorts_retention_pct']:.2f}%` vs `{q['min_retention_gate_pct']:.1f}%` gate, engagement `{q['engagement_pct']:.2f}%`)",
        f"- **Completed Today (IST):** `{report['today_shorts_completed']}` Shorts workflow runs",
        f"- **Queue Depth:** `{q['shorts_remaining']}` Shorts left (next: `{q['next_short_id']}`) | `{q['longs_remaining']}` Longs left (next: `{q['next_long_id']}`)",
        "",
        "## Alarms & Warnings",
    ]
    if report["alerts"]:
        lines.extend([f"- **ALARM:** {a}" for a in report["alerts"]])
    else:
        lines.append("- No workflow failures or critical alarms detected.")
    for w in report["warnings"]:
        lines.append(f"- **Warning:** {w}")

    lines.append("")
    lines.append("## Recent Workflow Runs (Last 26h)")
    if report["recent_runs"]:
        for r in report["recent_runs"]:
            lines.append(f"- `{r.get('name')}` — status=`{r.get('status')}`, conclusion=`{r.get('conclusion')}`, at=`{r.get('created_at')}`")
    else:
        lines.append("- No workflow runs recorded in the last 26 hours.")

    lines.append("")
    lines.append("## Latest Public YouTube Feed Entries")
    if report["rss_entries"]:
        for e in report["rss_entries"]:
            lines.append(f"- `{e['video_id']}` — {e['title']} ({e['published']})")
    else:
        lines.append("- Public YouTube RSS feed unavailable or empty.")

    return "\n".join(lines) + "\n"


def trigger_windows_alarm(status: str, message: str, force_sound: bool = False):
    """Play an audible beep sequence and open a timed non-blocking Windows alert."""
    if os.name != "nt":
        return
    if status != "ALERT" and not force_sound:
        return
    try:
        import winsound
        for freq, ms in ((980, 220), (1320, 260), (1560, 320), (1320, 220)):
            winsound.Beep(freq, ms)
    except Exception:
        pass
    try:
        ctypes.windll.user32.MessageBoxTimeoutW(
            0,
            message[:900],
            f"UnsolvedScience {status} Alarm",
            0x30 | 0x40000,
            0,
            12000,
        )
    except Exception:
        pass


def trigger_google_calendar_alarm(now_ist: datetime.datetime, report: dict) -> str | None:
    """Create a red Google Calendar failure alarm with default reminder when ALERT occurs."""
    if report.get("status") != "ALERT":
        return None
    if not shutil.which("gcalendar"):
        return "gcalendar CLI not available in this environment."

    summary_tag = "[FAILURE ALERT] @UnsolvedScience_Suraj"
    try:
        today_raw = subprocess.check_output(
            ["gcalendar", "readonly", "today", "--json"],
            text=True,
            timeout=15,
        )
        today_events = json.loads(today_raw or "[]")
        if any(summary_tag in (ev.get("summary") or "") for ev in today_events):
            return "Existing Google Calendar failure alarm already scheduled today."
    except Exception:
        pass

    start_dt = (now_ist + datetime.timedelta(minutes=12)).replace(microsecond=0)
    end_dt = start_dt + datetime.timedelta(minutes=15)
    desc = "\n".join(report.get("alerts", [])[:5]) or "YouTube automation failure detected."
    try:
        out = subprocess.check_output(
            [
                "gcalendar", "mutate", "create",
                "--summary", summary_tag,
                "--start", start_dt.isoformat(),
                "--end", end_dt.isoformat(),
                "--color", "11",
                "--transparency", "transparent",
                "--description", desc[:1500],
            ],
            text=True,
            stderr=subprocess.STDOUT,
            timeout=20,
        )
        for line in out.splitlines():
            if line.strip().startswith("Link:"):
                return line.strip()
        return out.strip() or "Google Calendar failure alarm created."
    except subprocess.CalledProcessError as exc:
        return f"Google Calendar alarm skipped/blocked: {(exc.output or str(exc)).strip()}"
    except Exception as exc:
        return f"Google Calendar alarm error: {exc}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["cloud-report", "local-alarm"], default="local-alarm")
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--test-alarm", action="store_true")
    ap.add_argument("--no-sound", action="store_true")
    ap.add_argument("--no-cleanup", action="store_true")
    args = ap.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        try:
            import cleanup_published_storage as CPS
            token = CPS.resolve_repo_token(args.repo, None)
        except Exception:
            pass
    now_ist = ist_now()
    report = evaluate_report(args.repo, token, now_ist, test_alarm=args.test_alarm)
    if args.mode == "cloud-report" and report.get("superseded_issues"):
        closed_nums = close_superseded_issues(args.repo, token, report["superseded_issues"])
        if closed_nums:
            print(f"CLOSED_SUPERSEDED_ISSUES={','.join(closed_nums)}")
    cleanup_res = None
    if args.mode == "local-alarm" and not args.no_cleanup:
        try:
            import cleanup_published_storage as CPS
            cleanup_res = CPS.cleanup_local(max_age_hours=3.0, dry_run=False)
        except Exception as exc:
            cleanup_res = {"error": str(exc)}

    md = format_markdown(report)
    if cleanup_res is not None:
        if "error" in cleanup_res:
            md += f"\n## Local Storage Cleanup (>= 2.5h)\n- Error: {cleanup_res['error']}\n"
        else:
            pc_mb = cleanup_res.get("pc", {}).get("reclaimed_mb", 0.0)
            chat_mb = cleanup_res.get("chat", {}).get("reclaimed_mb", 0.0)
            deleted_names = ", ".join(x["path"] for x in cleanup_res.get("deleted", [])) or "none"
            reg_count = 0
            reg_p = os.path.join(ROOT, "published_registry.json")
            if os.path.exists(reg_p):
                with open(reg_p, encoding="utf-8") as rf:
                    reg_count = len(json.load(rf).get("records", []))
            md += (
                f"\n## PC + Chat Storage Cleanup (>= 3.0h after upload, YouTube Touched: NEVER)\n"
                f"- Deleted `{len(cleanup_res.get('deleted', []))}` verified/aged folders ({deleted_names}) -> reclaimed **`{cleanup_res.get('reclaimed_mb', 0.0)} MB`** (`PC: {pc_mb} MB`, `Chat: {chat_mb} MB`).\n"
                f"- Duplicate-prevention ledger preserved safely (`published_registry.json`: `{reg_count}` verified records).\n"
            )

    out_dir = os.path.join(ROOT, "progress_reports")
    os.makedirs(out_dir, exist_ok=True)
    dated_path = os.path.join(out_dir, f"{now_ist.strftime('%Y-%m-%d')}.md")
    latest_path = os.path.join(out_dir, "latest_status.md")
    with open(dated_path, "w", encoding="utf-8") as f:
        f.write(md)
    with open(latest_path, "w", encoding="utf-8") as f:
        f.write(md)

    print(f"ALARM_STATUS={report['status']}")
    print(f"REPORT_PATH={dated_path}")
    print(md)

    if args.mode == "cloud-report" and report["status"] == "ALERT" and not args.test_alarm:
        issue_title = f"[FAILURE ALERT] Channel Automation Attention Needed ({now_ist.strftime('%Y-%m-%d')})"
        issue_res = open_failure_issue(args.repo, token, issue_title, md)
        if issue_res:
            print(f"FAILURE_ISSUE={issue_res}")

    if args.mode == "local-alarm" and report["status"] == "ALERT":
        cal_res = trigger_google_calendar_alarm(now_ist, report)
        if cal_res:
            print(f"CALENDAR_ALARM={cal_res}")
        if not args.no_sound:
            popup_msg = "\n".join(report["alerts"][:5])
            trigger_windows_alarm(report["status"], popup_msg, force_sound=args.test_alarm)

    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as f:
            f.write(f"alarm_status={report['status']}\n")


if __name__ == "__main__":
    main()
