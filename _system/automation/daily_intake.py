#!/usr/bin/env python3
"""Daily intake runner for approved sources.

This script is scheduler-friendly:

- It is safe to run often, but by default performs work only once every 24h.
- It polls approved feeds via `check_feeds.py`.
- It fetches official transcripts/captions first via `fetch_transcript.py`.
- For approved sources configured with `auto_fetch_transcript: "always"`, it
  falls back to local Whisper transcription when official transcripts are
  unavailable.
- It snapshots changed WeRead plugin exports into immutable raw book folders.
- It emits a bounded, persistent knowledge-growth queue for Codex. A queued
  item remains eligible until its inbox note is explicitly marked ingested.

The script does not mark human learning as consumed/reflected.
"""

from __future__ import annotations

import argparse
import ctypes
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SYSTEM = ROOT / "_system"
AUTOMATION = SYSTEM / "automation"
STATE_PATH = AUTOMATION / "state.json"
SOURCES_PATH = AUTOMATION / "sources.json"
SOURCE_REGISTRY_PATH = SYSTEM / "raw" / "source_registry.md"
INBOX = SYSTEM / "inbox"
WEREAD_INBOX = INBOX / "weread"
DEFAULT_MODEL = AUTOMATION / "models" / "ggml-small.bin"


TERMINAL_TRANSCRIPT_STATUSES = {
    "official_caption",
    "official_transcript",
    "machine_transcript",
}
DEFERRED_TRANSCRIPT_STATUSES = {
    "transcript_fetch_deferred",
}
TRANSCRIBE_STATUSES = {
    "needs_transcription",
    "official_transcript_metadata_found",
}


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso_now() -> str:
    return now_utc().replace(microsecond=0).isoformat()


def today_local() -> str:
    return dt.date.today().isoformat()


def load_json(path: Path, default: dict) -> dict:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def codex_sandbox_blocks_network() -> bool:
    """Detect the macOS Codex sandbox before a scheduled run mutates state."""
    if os.environ.get("CODEX_SANDBOX_NETWORK_DISABLED") != "1":
        return False
    if sys.platform != "darwin":
        return False
    try:
        sandbox = ctypes.CDLL("/usr/lib/system/libsystem_sandbox.dylib")
        sandbox.sandbox_check.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        sandbox.sandbox_check.restype = ctypes.c_int
        return sandbox.sandbox_check(os.getpid(), b"network-outbound", 0) != 0
    except (AttributeError, OSError):
        return False


def should_run(state: dict, force: bool, min_hours: int) -> bool:
    if force:
        return True
    last_completed = state.get("daily_intake", {}).get("last_completed")
    if not last_completed:
        return True
    try:
        last = dt.datetime.fromisoformat(last_completed)
    except ValueError:
        return True
    if last.tzinfo is None:
        last = last.replace(tzinfo=dt.timezone.utc)
    return now_utc() - last >= dt.timedelta(hours=min_hours)


def run_command(args: list[str], dry_run: bool) -> tuple[int, str]:
    print("+ " + " ".join(args))
    if dry_run:
        return 0, ""
    result = subprocess.run(
        args,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    return result.returncode, result.stdout


def frontmatter_value(content: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}:\s*(.*)$", content, flags=re.M)
    if not match:
        return ""
    return match.group(1).strip().strip('"')


def set_frontmatter_value(content: str, key: str, value: str) -> str:
    line = f"{key}: {value}"
    pattern = re.compile(rf"^{re.escape(key)}:\s*.*$", re.M)
    if pattern.search(content):
        return pattern.sub(line, content, count=1)
    if content.startswith("---\n"):
        return content.replace("---\n", f"---\n{line}\n", 1)
    return content


def note_source_id(content: str, sources: list[dict]) -> str:
    feed_url = frontmatter_value(content, "feed_url")
    creator = frontmatter_value(content, "creator")
    for source in sources:
        if source.get("feed_url") == feed_url or source.get("display_name") == creator:
            return source.get("source_id", "")
    return ""


def source_by_id(sources: list[dict]) -> dict[str, dict]:
    return {source.get("source_id", ""): source for source in sources}


def eligible_inbox_notes(sources: list[dict]) -> list[Path]:
    by_id = source_by_id(sources)
    notes: list[Path] = []
    for path in sorted(INBOX.glob("*.md")):
        content = path.read_text(encoding="utf-8", errors="replace")
        source_type = frontmatter_value(content, "source_type")
        if source_type not in {"podcast", "youtube"}:
            continue
        source_id = note_source_id(content, sources)
        source = by_id.get(source_id)
        if not source or source.get("auto_fetch_transcript") != "always":
            continue
        if frontmatter_value(content, "transcript_status") in TERMINAL_TRANSCRIPT_STATUSES:
            continue
        notes.append(path)
    return notes


def knowledge_growth_candidates(sources: list[dict], limit: int) -> list[dict]:
    """Return transcript-ready items that have not entered the wiki layer."""
    by_id = source_by_id(sources)
    candidates = []
    for path in INBOX.glob("*.md"):
        content = path.read_text(encoding="utf-8", errors="replace")
        source_type = frontmatter_value(content, "source_type")
        if source_type not in {"podcast", "youtube"}:
            continue
        source_id = note_source_id(content, sources)
        if source_id not in by_id:
            continue
        transcript_status = frontmatter_value(content, "transcript_status")
        if transcript_status not in TERMINAL_TRANSCRIPT_STATUSES:
            continue
        if frontmatter_value(content, "ingested").casefold() == "true":
            continue
        consumed = frontmatter_value(content, "consumed").casefold() == "true"
        reflected = frontmatter_value(content, "reflected").casefold() == "true"
        if reflected:
            completion_status = "reflected"
            completion_learning_status = "human_reflected"
        elif consumed:
            completion_status = "consumed"
            completion_learning_status = "human_consumed"
        else:
            completion_status = "kiwi_ready"
            completion_learning_status = "ai_draft"
        candidates.append(
            {
                "note": str(path.relative_to(ROOT)),
                "source_id": source_id,
                "source_type": source_type,
                "title": frontmatter_value(content, "title"),
                "creator": frontmatter_value(content, "creator"),
                "published": frontmatter_value(content, "published"),
                "transcript_status": transcript_status,
                "consumed": str(consumed).lower(),
                "reflected": str(reflected).lower(),
                "ingested": "false",
                "completion_status": completion_status,
                "completion_learning_status": completion_learning_status,
            }
        )
    candidates.sort(key=lambda item: (item["published"], item["note"]), reverse=True)
    return candidates[: max(limit, 0)]


def process_transcript(note: Path, model: Path, dry_run: bool) -> dict:
    content = note.read_text(encoding="utf-8", errors="replace")
    before_status = frontmatter_value(content, "transcript_status")
    result = {
        "note": str(note.relative_to(ROOT)),
        "before_status": before_status,
        "official_result": "",
        "machine_result": "",
        "status": "skipped",
    }

    code, output = run_command([sys.executable, "_system/automation/fetch_transcript.py", str(note), "--write"], dry_run)
    result["official_result"] = output.strip()
    if code != 0:
        result["status"] = "official_fetch_failed"
        return result
    if dry_run:
        result["status"] = "dry_run"
        return result

    content = note.read_text(encoding="utf-8", errors="replace")
    status = frontmatter_value(content, "transcript_status")
    if status in TERMINAL_TRANSCRIPT_STATUSES:
        result["status"] = status
        return result
    if status in DEFERRED_TRANSCRIPT_STATUSES:
        result["status"] = status
        return result
    if status not in TRANSCRIBE_STATUSES:
        result["status"] = f"not_transcribed_status_{status or 'blank'}"
        return result
    if not model.exists():
        content = set_frontmatter_value(content, "transcript_status", "needs_transcription_model_missing")
        note.write_text(content, encoding="utf-8")
        result["status"] = "model_missing"
        return result

    code, output = run_command(
        [
            sys.executable,
            "_system/automation/transcribe_media.py",
            str(note),
            "--model",
            str(model),
            "--gpu",
            "--write",
        ],
        dry_run,
    )
    result["machine_result"] = output.strip()
    result["status"] = "machine_transcript" if code == 0 else "machine_transcription_failed"
    return result


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def book_title_from_weread(path: Path, content: str) -> str:
    title = frontmatter_value(content, "book") or frontmatter_value(content, "title")
    if title:
        return title.split("（", 1)[0].split("(", 1)[0].strip()
    return path.stem.split(" ", 1)[0].split("（", 1)[0].split("(", 1)[0].strip()


def approved_book_titles() -> list[str]:
    if not SOURCE_REGISTRY_PATH.exists():
        return []
    titles = []
    for line in SOURCE_REGISTRY_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 3 or cells[1].lower() != "book" or cells[2].lower() not in {"yes", "true"}:
            continue
        title = cells[0].strip().removeprefix("《").removesuffix("》").strip()
        if title:
            titles.append(title)
    return titles


def normalize_book_title(title: str) -> str:
    return re.sub(r"[\W_]+", "", title.casefold(), flags=re.UNICODE)


def matched_approved_book_title(title: str, approved_titles: list[str]) -> str:
    normalized = normalize_book_title(title)
    for approved in approved_titles:
        approved_normalized = normalize_book_title(approved)
        if approved_normalized and (approved_normalized in normalized or normalized in approved_normalized):
            return approved
    return ""


def is_approved_book(title: str, approved_titles: list[str]) -> bool:
    return bool(matched_approved_book_title(title, approved_titles))


def snapshot_weread_exports(state: dict, dry_run: bool) -> list[dict]:
    if not WEREAD_INBOX.exists():
        return []
    approved_titles = approved_book_titles()
    weread_state = state.setdefault("weread_exports", {})
    snapshots = []
    for path in sorted(WEREAD_INBOX.glob("*.md")):
        if path.name.lower() in {"readme.md", "index.md"}:
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        export_title = book_title_from_weread(path, content)
        book_title = matched_approved_book_title(export_title, approved_titles)
        if not book_title:
            continue
        digest = file_hash(path)
        key = str(path.relative_to(ROOT))
        previous = weread_state.get(key, {})
        if previous.get("sha256") == digest:
            continue
        book_dir = SYSTEM / "raw" / "books" / book_title
        target = book_dir / f"weread_highlights_{today_local()}.md"
        if target.exists():
            if file_hash(target) == digest:
                action = "already_snapshotted"
            else:
                stamp = dt.datetime.now().strftime("%H%M%S")
                target = book_dir / f"weread_highlights_{today_local()}_{stamp}.md"
                action = "snapshot_companion"
        else:
            action = "snapshot"
        if not dry_run:
            book_dir.mkdir(parents=True, exist_ok=True)
            if action != "already_snapshotted":
                shutil.copy2(path, target)
            weread_state[key] = {
                "sha256": digest,
                "last_seen": iso_now(),
                "last_snapshot": str(target.relative_to(ROOT)),
            }
        snapshots.append(
            {
                "source": key,
                "book": book_title,
                "action": action,
                "target": str(target.relative_to(ROOT)),
            }
        )
    return snapshots


def append_log(summary: dict, dry_run: bool) -> None:
    if dry_run:
        return
    log = SYSTEM / "logs" / "log.md"
    transcript_count = len(summary.get("transcripts", []))
    weread_count = len(summary.get("weread_snapshots", []))
    growth_count = len(summary.get("knowledge_growth_candidates", []))
    lines = [
        "",
        f"## [{today_local()}] automation | Daily intake",
        "",
        f"- Ran daily intake at {summary['completed_at']}.",
        f"- Feed notes created: {len(summary.get('feed_created', []))}.",
        f"- Transcript items processed: {transcript_count}.",
        f"- WeRead snapshots processed: {weread_count}.",
        f"- Knowledge-growth items queued for Codex: {growth_count}.",
        "- Human consumed/reflected statuses were not changed.",
    ]
    log.write_text(log.read_text(encoding="utf-8").rstrip() + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Run even if the 24h window has not elapsed.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--feed-limit", type=int, default=10, help="Max new feed items per source.")
    parser.add_argument(
        "--growth-limit",
        type=int,
        default=2,
        help="Max transcript-ready items returned for wiki growth in one run.",
    )
    parser.add_argument("--min-hours", type=int, default=24)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument(
        "--skip-transcripts",
        action="store_true",
        help="Check feeds and WeRead without starting long media transcription jobs.",
    )
    args = parser.parse_args()

    state = load_json(STATE_PATH, {})
    if not should_run(state, args.force, args.min_hours):
        last_completed = state.get("daily_intake", {}).get("last_completed")
        print(f"skip daily intake; last completed at {last_completed}")
        return 0

    sources = load_json(SOURCES_PATH, {"sources": []}).get("sources", [])
    summary = {
        "started_at": iso_now(),
        "completed_at": "",
        "execution_error": "",
        "feed_created": [],
        "feed_sources": [],
        "feed_deferred": [],
        "feed_failed": [],
        "transcripts": [],
        "transcripts_skipped": args.skip_transcripts,
        "weread_snapshots": [],
        "knowledge_growth_candidates": [],
    }

    if not args.dry_run and codex_sandbox_blocks_network():
        summary["completed_at"] = iso_now()
        summary["execution_error"] = (
            "Codex sandbox blocks outbound network access. Trust this project, "
            "keep .codex/rules/personal-finance-kb.rules installed, and restart Codex."
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        print("daily intake blocked before state changes: " + summary["execution_error"], file=sys.stderr)
        return 3

    feed_cmd = [sys.executable, "_system/automation/check_feeds.py", "--limit", str(args.feed_limit)]
    if args.force:
        feed_cmd.append("--ignore-cache")
    if args.dry_run:
        feed_cmd.append("--dry-run")
    code, output = run_command(feed_cmd, args.dry_run)
    summary["feed_created"] = [
        line.removeprefix("create ").strip()
        for line in output.splitlines()
        if line.startswith("create ")
    ]
    summary["feed_sources"] = [
        line.removeprefix("source ").strip()
        for line in output.splitlines()
        if line.startswith("source ")
    ]
    summary["feed_deferred"] = [
        line.removeprefix("defer ").strip()
        for line in output.splitlines()
        if line.startswith("defer ")
    ]
    summary["feed_failed"] = [
        line.removeprefix("fail ").strip()
        for line in output.splitlines()
        if line.startswith("fail ")
    ]
    if code != 0:
        summary["completed_at"] = iso_now()
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        print("feed check failed; daily state was not advanced", file=sys.stderr)
        return code

    if not args.skip_transcripts:
        for note in eligible_inbox_notes(sources):
            summary["transcripts"].append(process_transcript(note, args.model, args.dry_run))

    summary["weread_snapshots"] = snapshot_weread_exports(state, args.dry_run)
    summary["knowledge_growth_candidates"] = knowledge_growth_candidates(sources, args.growth_limit)
    summary["completed_at"] = iso_now()

    if not args.dry_run:
        state["daily_intake"] = {
            "last_started": summary["started_at"],
            "last_completed": summary["completed_at"],
            "cadence_hours": args.min_hours,
            "last_summary": summary,
        }
        write_json(STATE_PATH, state)
        append_log(summary, args.dry_run)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
