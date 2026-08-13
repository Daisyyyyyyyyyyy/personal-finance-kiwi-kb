#!/usr/bin/env python3
"""Fail when the public repository would include private or local-only data."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
MAX_TRACKED_SIZE = 10 * 1024 * 1024
FORBIDDEN_EXACT = {
    ".env",
    "_system/raw/source_registry.md",
}
FORBIDDEN_PREFIXES = (
    ".claudian/",
    ".pnpm-store/",
    "00_Home.md",
    "dashboard/",
    "profile/",
    "wiki/",
    "_system/archive/",
    "_system/health/",
    "_system/inbox/",
    "_system/logs/",
    "_system/navigation/",
    "_system/source_cards/",
    "_system/tmp/",
    "_system/video_assets/",
)
HISTORICAL_PRIVATE_PREFIXES = tuple(
    prefix for prefix in FORBIDDEN_PREFIXES if prefix != "00_Home.md"
)
PRIVATE_MEDIA_SUFFIXES = {
    ".epub",
    ".m4a",
    ".mp3",
    ".mp4",
    ".pdf",
    ".wav",
    ".webm",
}
REQUIRED_PATHS = (
    ".codex/rules/personal-finance-kb.rules",
    "automation/daily_intake.py",
    "_system/raw/source_registry.example.md",
    "_system/repo/config/setup.example.json",
    "_system/repo/scripts/bootstrap_personal_finance_kb.py",
    "_system/repo/scripts/doctor.py",
    "_system/repo/scripts/init_personal_finance_kb.py",
    "_system/repo/scripts/install_media_tools.py",
    "_system/repo/scripts/install_whisper_model.py",
    "_system/repo/vault-template/.gitignore",
    "_system/repo/vault-template/_system/raw/source_registry.md",
    "_system/repo/vault-template/wiki/notes/穷查理宝典/穷查理宝典.note.md",
)
INTENTIONALLY_IGNORED_TEMPLATE_PATHS = {
    "_system/repo/vault-template/_system/raw/source_registry.md",
}


def git_output(*args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    ).stdout


def public_candidate_files() -> list[str]:
    output = git_output("ls-files", "--cached", "--others", "--exclude-standard")
    return [path for path in output.splitlines() if path]


def is_text(path: Path) -> bool:
    try:
        path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return False
    return True


def ignored(path: str) -> bool:
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", "--", path],
        cwd=ROOT,
        check=False,
    )
    return result.returncode == 0


def audit_history() -> list[str]:
    failures = []
    history_pattern = (
        r"/Users/[A-Za-z0-9._-]+/"
        r"|sk-[A-Za-z0-9]{20,}"
        r"|ghp_[A-Za-z0-9]{20,}"
        r"|AIza[A-Za-z0-9_-]{20,}"
    )
    # Audit only commits reachable from the release candidate. Local-only refs
    # may belong to a separate private vault and are not part of this push.
    for revision in git_output("rev-list", "HEAD").splitlines():
        metadata = git_output(
            "show",
            "-s",
            "--format=%an%n%ae%n%cn%n%ce",
            revision,
        )
        if ".local" in metadata.casefold():
            failures.append(f"local machine identity exists in commit metadata: {revision}")
        paths = git_output("ls-tree", "-r", "--name-only", revision).splitlines()
        for relative in paths:
            if relative == ".env" or relative.startswith(HISTORICAL_PRIVATE_PREFIXES):
                failures.append(f"private/local path exists in git history: {relative}")
            if Path(relative).suffix.casefold() in PRIVATE_MEDIA_SUFFIXES:
                failures.append(f"private/copyright-sensitive media exists in git history: {relative}")
        result = subprocess.run(
            ["git", "grep", "-I", "-n", "-E", history_pattern, revision],
            cwd=ROOT,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
        )
        if result.stdout.strip():
            failures.append(
                f"possible user path or token exists in git history at {result.stdout.splitlines()[0]}"
            )
    return failures


def main() -> int:
    failures: list[str] = []
    script_path = Path(__file__).resolve()
    user_path_pattern = re.compile("/" + r"Users/[A-Za-z0-9._-]+/")
    secret_patterns = (
        re.compile(r"sk-[A-Za-z0-9]{20,}"),
        re.compile(r"ghp_[A-Za-z0-9]{20,}"),
        re.compile(r"AIza[A-Za-z0-9_-]{20,}"),
    )

    for relative in public_candidate_files():
        path = ROOT / relative
        if relative in FORBIDDEN_EXACT or relative.startswith(FORBIDDEN_PREFIXES):
            failures.append(f"private/local path is tracked: {relative}")
        if path.suffix.casefold() in PRIVATE_MEDIA_SUFFIXES:
            failures.append(f"private/copyright-sensitive media is tracked: {relative}")
        if path.exists() and path.stat().st_size > MAX_TRACKED_SIZE:
            failures.append(f"tracked file exceeds 10 MiB: {relative}")
        if path.resolve() == script_path or not path.exists() or not is_text(path):
            continue
        content = path.read_text(encoding="utf-8")
        if user_path_pattern.search(content):
            failures.append(f"absolute macOS user path found: {relative}")
        if any(pattern.search(content) for pattern in secret_patterns):
            failures.append(f"possible API token found: {relative}")

    for relative in REQUIRED_PATHS:
        path = ROOT / relative
        if not path.exists():
            failures.append(f"required public file is missing: {relative}")
        elif ignored(relative) and relative not in INTENTIONALLY_IGNORED_TEMPLATE_PATHS:
            failures.append(f"required public file is ignored by git: {relative}")

    if not ignored("_system/raw/source_registry.md"):
        failures.append("active _system/raw/source_registry.md must be ignored")
    failures.extend(audit_history())

    if failures:
        print("Public release check failed:")
        for failure in sorted(set(failures)):
            print(f"- {failure}")
        return 1

    print("Public release check passed.")
    print("- Active registry and personal vault content are excluded.")
    print("- No public-candidate private media, oversized files, user paths, or common token formats found.")
    print("- Existing git history passed the same private-path/media/token audit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
