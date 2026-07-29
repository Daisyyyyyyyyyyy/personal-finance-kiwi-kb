#!/usr/bin/env python3
"""Install vault-local media helpers used by transcript automation."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


PACKAGES = [
    "yt-dlp>=2026.7.4",
    "imageio-ffmpeg>=0.6.0",
    "opencc-python-reimplemented>=0.1.7",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vault", default=".", help="Path to the Obsidian vault.")
    parser.add_argument("--upgrade", action="store_true", help="Upgrade existing local packages.")
    args = parser.parse_args()

    vault = Path(args.vault).expanduser().resolve()
    if not vault.exists():
        raise SystemExit(f"Vault path does not exist: {vault}")

    vendor = vault / "_system" / "automation" / ".vendor"
    vendor.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--target",
        str(vendor),
    ]
    if args.upgrade:
        command.append("--upgrade")
    command.extend(PACKAGES)
    print("Installing vault-local media tools:")
    print("- yt-dlp for YouTube audio")
    print("- ffmpeg binary for audio conversion")
    print("- OpenCC for Simplified Chinese normalization")
    subprocess.run(command, check=True)
    print(f"Media tools installed in: {vendor}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
