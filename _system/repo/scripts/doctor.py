#!/usr/bin/env python3
"""Validate that a Personal Finance Kiwi KB vault is operational."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


REQUIRED_FILES = (
    "00_Home.md",
    "AGENTS.md",
    ".gitignore",
    ".codex/rules/personal-finance-kb.rules",
    "automation/daily_intake.py",
    "_system/automation/daily_intake.py",
    "_system/automation/sources.json",
    "_system/automation/local_settings.json",
    "_system/automation/bootstrap_receipt.json",
    "_system/raw/source_registry.md",
    "_system/navigation/index.md",
    "_system/logs/log.md",
)
PRIVACY_PATTERNS = (
    ".env",
    "_system/raw/",
    "_system/inbox/",
    "_system/automation/sources.json",
    "_system/automation/local_settings.json",
    "_system/automation/models/",
    "profile/",
    "dashboard/",
)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def vendor_importable(vault: Path, module: str) -> bool:
    vendor = vault / "_system" / "automation" / ".vendor"
    result = subprocess.run(
        [sys.executable, "-c", f"import sys; sys.path.insert(0, {str(vendor)!r}); import {module}"],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return result.returncode == 0


def run_doctor(vault: Path, require_automation: bool) -> dict:
    vault = vault.expanduser().resolve()
    failures = []
    warnings = []
    for relative in REQUIRED_FILES:
        if not (vault / relative).exists():
            failures.append(f"missing required file: {relative}")

    gitignore = vault / ".gitignore"
    if gitignore.exists():
        content = gitignore.read_text(encoding="utf-8")
        for pattern in PRIVACY_PATTERNS:
            if pattern not in content:
                failures.append(f"privacy ignore missing: {pattern}")

    settings_path = vault / "_system" / "automation" / "local_settings.json"
    settings = load_json(settings_path) if settings_path.exists() else {}
    transcript = settings.get("transcript_policy", {})
    if transcript.get("mode") == "local_whisper":
        model = vault / "_system" / "automation" / "models" / transcript.get(
            "local_model", "ggml-small.bin"
        )
        if not model.exists():
            failures.append(f"local Whisper model missing: {model.name}")
        if not (shutil.which("whisper-cli") or shutil.which("main")):
            failures.append("whisper.cpp command missing: whisper-cli")
        if not vendor_importable(vault, "yt_dlp"):
            failures.append("vault-local yt-dlp missing")
        try:
            ffmpeg_ok = vendor_importable(vault, "imageio_ffmpeg")
        except OSError:
            ffmpeg_ok = False
        if not (shutil.which("ffmpeg") or ffmpeg_ok or shutil.which("afconvert")):
            failures.append("audio converter missing: ffmpeg or afconvert")

    automation_receipt = vault / "_system" / "automation" / "automation_receipt.json"
    if require_automation:
        if not automation_receipt.exists():
            failures.append("daily automation receipt missing")
        else:
            receipt = load_json(automation_receipt)
            if receipt.get("status") != "ACTIVE":
                failures.append("daily automation is not confirmed ACTIVE")
            if receipt.get("runner") != "python3 automation/daily_intake.py":
                failures.append("daily automation runner is not the approved entrypoint")
            if receipt.get("consumed_reflected_unchanged") is not True:
                failures.append("daily automation must preserve consumed/reflected")
    elif not automation_receipt.exists():
        warnings.append("daily automation has not been confirmed yet")

    runner = vault / "automation" / "daily_intake.py"
    if runner.exists():
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [
                sys.executable,
                str(runner),
                "--force",
                "--dry-run",
                "--skip-transcripts",
            ],
            cwd=vault,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        if result.returncode != 0:
            failures.append(f"daily intake dry-run failed: {result.stdout.strip()[-500:]}")

    return {
        "vault": str(vault),
        "status": "ready" if not failures else "blocked",
        "failures": failures,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vault", type=Path, default=Path("."))
    parser.add_argument("--require-automation", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = run_doctor(args.vault, args.require_automation)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "ready" else 1


if __name__ == "__main__":
    raise SystemExit(main())
