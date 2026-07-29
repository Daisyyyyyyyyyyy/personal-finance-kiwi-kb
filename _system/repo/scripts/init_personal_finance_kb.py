#!/usr/bin/env python3
"""Configure an existing Personal Finance Kiwi KB vault.

End users should normally run `bootstrap_personal_finance_kb.py`, which copies
the immutable public template to an external vault before calling this module.
This script supports both guided prompts and a non-interactive JSON config.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


TRANSCRIPT_MODES = {"local_whisper", "api_fallback", "metadata_only"}
WHISPER_MODELS = {"ggml-base.bin", "ggml-small.bin", "ggml-medium.bin"}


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
        channel_url = f"https://www.youtube.com/channel/{channel_id}" if channel_id else ""
        return value, channel_url
    match = re.search(r"/channel/([^/?#]+)", value)
    if match:
        channel_id = match.group(1)
        return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}", value
    print("  Paste the channel RSS URL, for example:")
    print("  https://www.youtube.com/feeds/videos.xml?channel_id=...")
    return ask("YouTube feed URL"), value


def collect_youtube_sources() -> list[dict]:
    sources = []
    if not ask_yes_no("Add YouTube channels?", True):
        return sources
    while True:
        name = ask("YouTube channel display name")
        if not name:
            break
        feed_url, channel_url = youtube_feed_from_input(ask("Channel URL or RSS feed URL"))
        sources.append(
            {
                "source_id": slugify(name, f"youtube_{len(sources) + 1}"),
                "display_name": name,
                "type": "youtube",
                "feed_url": feed_url,
                "channel_url": channel_url,
            }
        )
        if not ask_yes_no("Add another YouTube channel?", False):
            break
    return sources


def collect_bilibili_sources() -> list[dict]:
    sources = []
    if not ask_yes_no("Add Bilibili creators?", False):
        return sources
    while True:
        name = ask("Bilibili creator display name")
        if not name:
            break
        channel_url = ask("Bilibili space URL, e.g. https://space.bilibili.com/123456")
        fallback = ask("Optional same-creator YouTube RSS fallback", "")
        source = {
            "source_id": slugify(name, f"bilibili_{len(sources) + 1}"),
            "display_name": name,
            "type": "bilibili",
            "feed_url": channel_url,
            "channel_url": channel_url,
        }
        if fallback:
            source["fallback_feed_url"] = fallback
        sources.append(source)
        if not ask_yes_no("Add another Bilibili creator?", False):
            break
    return sources


def collect_podcast_sources() -> list[dict]:
    sources = []
    if not ask_yes_no("Add podcast RSS feeds?", True):
        return sources
    while True:
        name = ask("Podcast display name")
        if not name:
            break
        sources.append(
            {
                "source_id": slugify(name, f"podcast_{len(sources) + 1}"),
                "display_name": name,
                "type": "podcast",
                "feed_url": ask("Podcast RSS feed URL"),
            }
        )
        if not ask_yes_no("Add another podcast?", False):
            break
    return sources


def collect_books() -> list[dict]:
    books = []
    if not ask_yes_no("Add planned books?", True):
        return books
    while True:
        title = ask("Book title")
        if not title:
            break
        books.append(
            {
                "title": title,
                "creator": ask("Author / creator", ""),
                "status": ask("Status", "planned"),
            }
        )
        if not ask_yes_no("Add another book?", False):
            break
    return books


def choose_transcript_policy() -> dict:
    print("\nTranscript options:")
    print("  1. local_whisper - privacy-first local transcription")
    print("  2. api_fallback - API ASR only with explicit approval")
    print("  3. metadata_only - do not auto-transcribe")
    choice = ask("Choose transcript mode", "local_whisper")
    aliases = {
        "1": "local_whisper",
        "local": "local_whisper",
        "whisper": "local_whisper",
        "2": "api_fallback",
        "api": "api_fallback",
        "3": "metadata_only",
        "none": "metadata_only",
    }
    mode = aliases.get(choice, choice)
    model = ask("Local Whisper model", "ggml-small.bin") if mode == "local_whisper" else "ggml-small.bin"
    return {"mode": mode, "local_model": model}


def collect_interactive_config() -> dict:
    cadence = int(ask("Update cadence in hours", "24"))
    transcript_policy = choose_transcript_policy()
    install = {"media_tools": False, "whisper_model": False, "whisper_cpp": False}
    if transcript_policy["mode"] == "local_whisper":
        install["media_tools"] = ask_yes_no("Install local yt-dlp, ffmpeg, and OpenCC?", True)
        install["whisper_model"] = ask_yes_no("Download the local Whisper model?", True)
        install["whisper_cpp"] = ask_yes_no("Install whisper.cpp when Homebrew is available?", True)
    return {
        "language": "zh-CN",
        "cadence_hours": cadence,
        "transcript_policy": transcript_policy,
        "sources": collect_youtube_sources() + collect_bilibili_sources() + collect_podcast_sources(),
        "books": collect_books(),
        "install": install,
    }


def normalize_source(source: dict, index: int, transcript_mode: str) -> dict:
    source_type = str(source.get("type", "")).strip().lower()
    if source_type not in {"youtube", "podcast", "bilibili"}:
        raise ValueError(f"Unsupported source type at index {index}: {source_type or 'missing'}")
    display_name = str(source.get("display_name", "")).strip()
    feed_url = str(source.get("feed_url", "")).strip()
    if not display_name or not feed_url:
        raise ValueError(f"Source {index} requires display_name and feed_url")
    normalized = {
        **source,
        "source_id": source.get("source_id") or slugify(display_name, f"{source_type}_{index + 1}"),
        "display_name": display_name,
        "type": source_type,
        "feed_url": feed_url,
        "approved": True,
        "auto_check_updates": True,
        "auto_create_inbox_note": True,
        "auto_fetch_transcript": (
            "never"
            if source_type == "bilibili" or transcript_mode == "metadata_only"
            else "always"
        ),
        "requires_human_reflection": True,
    }
    return normalized


def normalize_config(config: dict) -> dict:
    transcript_policy = config.get("transcript_policy", {})
    mode = transcript_policy.get("mode", "local_whisper")
    model = transcript_policy.get("local_model", "ggml-small.bin")
    if mode not in TRANSCRIPT_MODES:
        raise ValueError(f"Unsupported transcript mode: {mode}")
    if model not in WHISPER_MODELS:
        raise ValueError(f"Unsupported Whisper model: {model}")
    cadence = int(config.get("cadence_hours", 24))
    if cadence <= 0:
        raise ValueError("cadence_hours must be positive")
    sources = [
        normalize_source(source, index, mode)
        for index, source in enumerate(config.get("sources", []))
    ]
    books = []
    for book in config.get("books", []):
        title = str(book.get("title", "")).strip()
        if not title:
            raise ValueError("Every book requires a title")
        books.append(
            {
                "title": title,
                "creator": str(book.get("creator", "")).strip(),
                "status": str(book.get("status", "planned")).strip() or "planned",
            }
        )
    install = config.get("install", {})
    return {
        "language": config.get("language", "zh-CN"),
        "cadence_hours": cadence,
        "transcript_policy": {"mode": mode, "local_model": model},
        "sources": sources,
        "books": books,
        "install": {
            "media_tools": bool(install.get("media_tools", False)),
            "whisper_model": bool(install.get("whisper_model", False)),
            "whisper_cpp": bool(install.get("whisper_cpp", False)),
        },
    }


def render_source_registry(
    sources: list[dict],
    books: list[dict],
    cadence_hours: int,
    transcript_policy: dict,
) -> str:
    rows = []
    creators = []
    for source in sources:
        rows.append(
            f'| {source["display_name"]} | {source["type"]} | yes | yes | yes | '
            f'{source["auto_fetch_transcript"]} | User-approved during setup |'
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
                    f"- Automation: every {cadence_hours}h; transcript `{transcript_policy['mode']}`.",
                ]
            )
        )
    book_rows = [
        f'| {book["title"]} | {book.get("creator", "")} | {book.get("status", "planned")} |'
        for book in books
    ]
    return f"""---
type: source-registry
title: Source Registry
updated: {dt.date.today().isoformat()}
---

# Source Registry

This file is the trusted source list. The agent may not add new trusted sources without explicit user approval.

## Automation Policy

| Source | Type | Approved | Auto-check updates | Auto-create inbox note | Auto-fetch transcript | Notes |
|---|---|---:|---:|---:|---:|---|
{chr(10).join(rows) if rows else "| | | | | | | |"}

## Approved Creators

{chr(10).join(creators) if creators else "No approved sources yet."}

## Approved Book List

| Title | Author / Creator | Status |
|---|---|---|
{chr(10).join(book_rows) if book_rows else "| | | |"}

## Candidate Sources

Candidates are not trusted until the user explicitly approves them.
"""


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def copy_support_files(repo_root: Path, vault: Path, force: bool) -> None:
    copy_specs = [
        (repo_root / "_system" / "automation", vault / "_system" / "automation", {"*.py", "*.md"}),
        (repo_root / "_system" / "templates", vault / "_system" / "templates", {"*.md"}),
        (
            repo_root / "_system" / "repo" / "scripts",
            vault / "_system" / "automation",
            {"doctor.py", "install_whisper_model.py", "install_media_tools.py"},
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
                if source.name.startswith(".") or source.name.startswith("test_"):
                    continue
                target = target_dir / source.name
                if target.exists() and not force:
                    continue
                shutil.copy2(source, target)


def install_dependencies(repo_root: Path, vault: Path, config: dict) -> None:
    if config["transcript_policy"]["mode"] != "local_whisper":
        return
    install = config["install"]
    scripts = repo_root / "_system" / "repo" / "scripts"
    if install["media_tools"]:
        subprocess.run(
            [sys.executable, str(scripts / "install_media_tools.py"), "--vault", str(vault)],
            check=True,
        )
    if install["whisper_model"]:
        command = [
            sys.executable,
            str(scripts / "install_whisper_model.py"),
            "--vault",
            str(vault),
            "--model",
            config["transcript_policy"]["local_model"],
            "--yes",
        ]
        if install["whisper_cpp"]:
            command.append("--install-whisper-cpp")
        subprocess.run(command, check=True)


def apply_setup(
    repo_root: Path,
    vault: Path,
    config: dict,
    *,
    force: bool = False,
    skip_dependencies: bool = False,
) -> dict:
    config = normalize_config(config)
    if not vault.exists():
        raise ValueError(f"Vault path does not exist: {vault}")
    copy_support_files(repo_root, vault, force)
    automation_dir = vault / "_system" / "automation"
    raw_dir = vault / "_system" / "raw"
    sources_path = automation_dir / "sources.json"
    settings_path = automation_dir / "local_settings.json"
    registry_path = raw_dir / "source_registry.md"
    for path in (sources_path, settings_path, registry_path):
        if path.exists() and not force:
            raise ValueError(f"{path} already exists; use --force only for intentional reconfiguration")
    write_json(sources_path, {"sources": config["sources"]})
    write_json(
        settings_path,
        {
            "language": config["language"],
            "update_cadence_hours": config["cadence_hours"],
            "transcript_policy": config["transcript_policy"],
            "created_by": "_system/repo/scripts/bootstrap_personal_finance_kb.py",
        },
    )
    raw_dir.mkdir(parents=True, exist_ok=True)
    registry_path.write_text(
        render_source_registry(
            config["sources"],
            config["books"],
            config["cadence_hours"],
            config["transcript_policy"],
        ),
        encoding="utf-8",
    )
    if not skip_dependencies:
        install_dependencies(repo_root, vault, config)
    return {
        "vault": str(vault),
        "sources": str(sources_path),
        "settings": str(settings_path),
        "registry": str(registry_path),
        "transcript_mode": config["transcript_policy"]["mode"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vault", default=".", help="Existing Obsidian vault path.")
    parser.add_argument("--config", type=Path, help="JSON setup config.")
    parser.add_argument("--non-interactive", action="store_true")
    parser.add_argument("--skip-dependencies", action="store_true")
    parser.add_argument("--force", action="store_true", help="Intentionally overwrite local config.")
    args = parser.parse_args()

    vault = Path(args.vault).expanduser().resolve()
    if not vault.exists():
        raise SystemExit(f"Vault path does not exist: {vault}; use bootstrap_personal_finance_kb.py")
    if args.config:
        config = json.loads(args.config.expanduser().read_text(encoding="utf-8"))
    elif args.non_interactive:
        raise SystemExit("--non-interactive requires --config")
    else:
        print("\nPersonal Finance Kiwi KB guided setup\n")
        config = collect_interactive_config()
    repo_root = Path(__file__).resolve().parents[3]
    try:
        summary = apply_setup(
            repo_root,
            vault,
            config,
            force=args.force,
            skip_dependencies=args.skip_dependencies,
        )
    except ValueError as error:
        raise SystemExit(str(error)) from error
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("Next: create the local daily automation, write its receipt, then run doctor.py.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
