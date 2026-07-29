#!/usr/bin/env python3
"""Guided setup for a Personal Finance Kiwi KB vault.

This script collects the minimum user-owned configuration needed to make a
fresh vault operational:

- approved YouTube channels
- approved podcast RSS feeds
- planned books
- update cadence
- transcript preference

It writes local configuration files and can install the explicitly selected
local transcription dependencies. It never marks a source consumed/reflected.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{prompt}{suffix}: ").strip()
    return value or default


def ask_yes_no(prompt: str, default: bool = True) -> bool:
    default_text = "Y/n" if default else "y/N"
    while True:
        value = input(f"{prompt} [{default_text}]: ").strip().lower()
        if not value:
            return default
        if value in {"y", "yes", "是", "好"}:
            return True
        if value in {"n", "no", "否", "不用"}:
            return False
        print("Please answer yes or no.")


def slugify(value: str, fallback: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"https?://", "", value)
    value = re.sub(r"[^\w\u4e00-\u9fff]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    return value[:60] or fallback


def youtube_feed_from_input(value: str) -> tuple[str, str]:
    value = value.strip()
    if "feeds/videos.xml" in value:
        match = re.search(r"channel_id=([^&]+)", value)
        channel_id = match.group(1) if match else ""
        return value, f"https://www.youtube.com/channel/{channel_id}" if channel_id else ""
    match = re.search(r"/channel/([^/?#]+)", value)
    if match:
        channel_id = match.group(1)
        return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}", value
    print("  Could not derive an RSS feed from this YouTube URL.")
    print("  Paste the channel RSS URL, e.g. https://www.youtube.com/feeds/videos.xml?channel_id=...")
    feed = ask("YouTube feed URL")
    return feed, value


def collect_youtube_sources() -> list[dict]:
    sources: list[dict] = []
    if not ask_yes_no("Add YouTube channels?", True):
        return sources
    while True:
        name = ask("YouTube channel display name")
        if not name:
            break
        url = ask("Channel URL or RSS feed URL")
        feed_url, channel_url = youtube_feed_from_input(url)
        source_id = slugify(name, f"youtube_{len(sources) + 1}")
        sources.append(
            {
                "source_id": source_id,
                "display_name": name,
                "type": "youtube",
                "feed_url": feed_url,
                "channel_url": channel_url,
                "approved": True,
                "auto_check_updates": True,
                "auto_create_inbox_note": True,
                "auto_fetch_transcript": "always",
                "requires_human_reflection": True,
            }
        )
        if not ask_yes_no("Add another YouTube channel?", False):
            break
    return sources


def collect_bilibili_sources() -> list[dict]:
    sources: list[dict] = []
    if not ask_yes_no("Add Bilibili creators?", False):
        return sources
    while True:
        name = ask("Bilibili creator display name")
        if not name:
            break
        channel_url = ask("Bilibili space URL, e.g. https://space.bilibili.com/123456")
        if not re.search(r"space\.bilibili\.com/\d+", channel_url):
            print("  Warning: the URL should contain a numeric Bilibili space ID.")
        fallback_feed_url = ask(
            "Optional same-creator YouTube RSS fallback (leave blank to disable)",
            "",
        )
        source_id = slugify(name, f"bilibili_{len(sources) + 1}")
        source = {
            "source_id": source_id,
            "display_name": name,
            "type": "bilibili",
            "feed_url": channel_url,
            "channel_url": channel_url,
            "approved": True,
            "auto_check_updates": True,
            "auto_create_inbox_note": True,
            "auto_fetch_transcript": "never",
            "requires_human_reflection": True,
        }
        if fallback_feed_url:
            source["fallback_feed_url"] = fallback_feed_url
        sources.append(source)
        if not ask_yes_no("Add another Bilibili creator?", False):
            break
    return sources


def collect_podcast_sources() -> list[dict]:
    sources: list[dict] = []
    if not ask_yes_no("Add podcast RSS feeds?", True):
        return sources
    while True:
        name = ask("Podcast display name")
        if not name:
            break
        feed_url = ask("Podcast RSS feed URL")
        source_id = slugify(name, f"podcast_{len(sources) + 1}")
        sources.append(
            {
                "source_id": source_id,
                "display_name": name,
                "type": "podcast",
                "feed_url": feed_url,
                "approved": True,
                "auto_check_updates": True,
                "auto_create_inbox_note": True,
                "auto_fetch_transcript": "always",
                "requires_human_reflection": True,
            }
        )
        if not ask_yes_no("Add another podcast?", False):
            break
    return sources


def collect_books() -> list[dict]:
    books: list[dict] = []
    if not ask_yes_no("Add planned books?", True):
        return books
    while True:
        title = ask("Book title")
        if not title:
            break
        creator = ask("Author / creator", "")
        status = ask("Status", "planned")
        books.append({"title": title, "creator": creator, "status": status})
        if not ask_yes_no("Add another book?", False):
            break
    return books


def choose_transcript_policy() -> dict:
    print("\nTranscript options:")
    print("  1. local_whisper - recommended privacy-first fallback for long audio/video; local transcription is free after model download")
    print("  2. api_fallback - official captions first, then API ASR if user approves")
    print("  3. metadata_only - do not auto-transcribe")
    choice = ask("Choose transcript mode", "local_whisper")
    if choice in {"1", "local", "local_whisper", "whisper"}:
        mode = "local_whisper"
    elif choice in {"2", "api", "api_fallback"}:
        mode = "api_fallback"
    elif choice in {"3", "metadata_only", "none"}:
        mode = "metadata_only"
    else:
        mode = choice
    model = "ggml-small.bin"
    if mode == "local_whisper":
        model = ask("Local Whisper model", "ggml-small.bin")
    return {"mode": mode, "local_model": model}


def maybe_install_local_whisper_model(vault: Path, model: str) -> None:
    print("\nLocal Whisper note:")
    print("- The recommended local model is free to use after download.")
    print("- Long podcast/video transcription can run locally without ASR API fees.")
    print("- Audio stays on this machine unless you later choose an API fallback.")
    if not ask_yes_no(f"Download/install the local Whisper model `{model}` now?", True):
        print("Skipped model download. You can run install_whisper_model.py later.")
        return
    installer = Path(__file__).resolve().parent / "install_whisper_model.py"
    subprocess.run([sys.executable, str(installer), "--vault", str(vault), "--model", model, "--yes"], check=True)


def maybe_install_media_tools(vault: Path) -> None:
    if not ask_yes_no("Install vault-local yt-dlp, ffmpeg, and OpenCC now?", True):
        print("Skipped media tools. Run install_media_tools.py before automatic transcription.")
        return
    installer = Path(__file__).resolve().parent / "install_media_tools.py"
    subprocess.run([sys.executable, str(installer), "--vault", str(vault)], check=True)


def render_source_registry(sources: list[dict], books: list[dict], cadence_hours: int, transcript_policy: dict) -> str:
    rows = []
    creators = []
    for source in sources:
        auto_fetch = "always" if transcript_policy["mode"] != "metadata_only" else "no"
        rows.append(
            f'| {source["display_name"]} | {source["type"]} | yes | yes | yes | {auto_fetch} | User-approved during guided setup |'
        )
        creators.append(
            "\n".join(
                [
                    f'### {source["display_name"]}',
                    "",
                    f'- Type: {source["type"]}',
                    f'- Feed URL: {source["feed_url"]}',
                    *(
                        [f'- Fallback feed URL: {source["fallback_feed_url"]}']
                        if source.get("fallback_feed_url")
                        else []
                    ),
                    "- Role in vault: user-approved source.",
                    f"- Current automation state: check every {cadence_hours}h; transcript mode `{transcript_policy['mode']}`.",
                ]
            )
        )
    book_rows = []
    for book in books:
        creator = book.get("creator") or ""
        book_rows.append(f'| {book["title"]} | {creator} | {book["status"]} |')
    if not rows:
        rows.append("| | | | | | | |")
    if not creators:
        creators.append("No approved creators yet.")
    if not book_rows:
        book_rows.append("| | | |")
    return f"""---
type: source-registry
title: Source Registry
updated: 2026-07-10
---

# Source Registry

This file is the trusted source list. The agent may not add new trusted sources without explicit user approval.

## Automation Policy

| Source | Type | Approved | Auto-check updates | Auto-create inbox note | Auto-fetch transcript | Notes |
|---|---|---:|---:|---:|---:|---|
{chr(10).join(rows)}

## Approved Creators

{chr(10).join(creators)}

## Approved Book List

| Title | Author / Creator | Status |
|---|---|---|
{chr(10).join(book_rows)}

## Candidate Sources

Use this section for sources the agent or user may want to evaluate later. Candidate sources are not trusted until moved above by the user.
"""


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def copy_support_files(repo_root: Path, vault: Path, force: bool) -> None:
    """Copy reusable automation scripts/templates into the target vault."""
    copy_specs = [
        (repo_root / "_system" / "automation", vault / "_system" / "automation", {"*.py", "*.md"}),
        (repo_root / "_system" / "templates", vault / "_system" / "templates", {"*.md"}),
        (
            repo_root / "_system" / "repo" / "scripts",
            vault / "_system" / "automation",
            {"install_whisper_model.py", "install_media_tools.py"},
        ),
        (repo_root / "automation", vault / "automation", {"*.py"}),
        (repo_root / ".codex" / "rules", vault / ".codex" / "rules", {"*.rules"}),
    ]
    for source_dir, target_dir, patterns in copy_specs:
        if not source_dir.exists():
            continue
        target_dir.mkdir(parents=True, exist_ok=True)
        for pattern in patterns:
            for source in source_dir.glob(pattern):
                if source.name.startswith("."):
                    continue
                if source.name.startswith("test_"):
                    continue
                target = target_dir / source.name
                if target.exists() and not force:
                    continue
                shutil.copy2(source, target)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vault", default=".", help="Path to the Obsidian vault.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing config files.")
    args = parser.parse_args()

    vault = Path(args.vault).expanduser().resolve()
    if not vault.exists():
        raise SystemExit(f"Vault path does not exist: {vault}")

    print("\nPersonal Finance Kiwi KB guided setup\n")
    cadence_hours = int(ask("Update cadence in hours", "24"))
    transcript_policy = choose_transcript_policy()
    sources = collect_youtube_sources() + collect_bilibili_sources() + collect_podcast_sources()
    books = collect_books()

    project_root = Path(__file__).resolve().parents[3]
    copy_support_files(project_root, vault, args.force)

    automation_dir = vault / "_system" / "automation"
    raw_dir = vault / "_system" / "raw"
    sources_path = automation_dir / "sources.json"
    policy_path = automation_dir / "local_settings.json"
    registry_path = raw_dir / "source_registry.md"

    for path in [sources_path, policy_path, registry_path]:
        if path.exists() and not args.force:
            raise SystemExit(f"{path} already exists. Re-run with --force to overwrite.")

    write_json(sources_path, {"sources": sources})
    write_json(
        policy_path,
        {
            "update_cadence_hours": cadence_hours,
            "transcript_policy": transcript_policy,
            "created_by": "_system/repo/scripts/init_personal_finance_kb.py",
        },
    )
    raw_dir.mkdir(parents=True, exist_ok=True)
    registry_path.write_text(
        render_source_registry(sources, books, cadence_hours, transcript_policy),
        encoding="utf-8",
    )

    if transcript_policy["mode"] == "local_whisper":
        maybe_install_media_tools(vault)
        maybe_install_local_whisper_model(vault, transcript_policy["local_model"])

    print("\nSetup complete.")
    print(f"- Sources: {sources_path}")
    print(f"- Local settings: {policy_path}")
    print(f"- Source registry: {registry_path}")
    codex_rule = vault / ".codex" / "rules" / "personal-finance-kb.rules"
    if codex_rule.exists():
        print(f"- Codex scheduled-task rule: {codex_rule}")
        print("  Trust this vault project, then fully restart Codex once before the first scheduled run.")
    if transcript_policy["mode"] == "local_whisper":
        print("\nNext: install whisper.cpp if the installer reported it is missing, then run the health check.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
