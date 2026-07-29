#!/usr/bin/env python3
"""Install the recommended local Whisper model for this vault.

This downloads only the model file. It does not upload audio, does not call
any API, and does not commit the model to git.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path


MODEL_URLS = {
    "ggml-base.bin": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin",
    "ggml-small.bin": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin",
    "ggml-medium.bin": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-medium.bin",
}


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


def download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".download")

    def report(blocks: int, block_size: int, total_size: int) -> None:
        if total_size <= 0:
            return
        downloaded = min(blocks * block_size, total_size)
        percent = downloaded * 100 / total_size
        mb_done = downloaded / 1024 / 1024
        mb_total = total_size / 1024 / 1024
        print(f"\rDownloading {target.name}: {percent:5.1f}% ({mb_done:.1f}/{mb_total:.1f} MB)", end="")

    try:
        urllib.request.urlretrieve(url, tmp, reporthook=report)
        print()
        tmp.replace(target)
    finally:
        if tmp.exists():
            tmp.unlink()


def maybe_install_whisper_cpp(auto_install: bool) -> None:
    if shutil.which("whisper-cli") or shutil.which("whisper-cpp") or shutil.which("main"):
        print("whisper.cpp command appears to be installed.")
        return

    print("whisper.cpp command was not found.")
    if not shutil.which("brew"):
        print("Homebrew was not found. Install whisper.cpp later, or use your own transcription command.")
        return

    if not auto_install and not ask_yes_no("Install whisper.cpp with Homebrew now?", True):
        print("Skipped whisper.cpp install. The model can still be downloaded now.")
        return

    subprocess.run(["brew", "install", "whisper-cpp"], check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vault", default=".", help="Path to the Obsidian vault.")
    parser.add_argument("--model", default="ggml-small.bin", choices=sorted(MODEL_URLS))
    parser.add_argument("--models-dir", default="_system/automation/models")
    parser.add_argument("--yes", action="store_true", help="Do not prompt before downloading.")
    parser.add_argument(
        "--install-whisper-cpp",
        action="store_true",
        help="Also install whisper.cpp with Homebrew when it is missing.",
    )
    args = parser.parse_args()

    vault = Path(args.vault).expanduser().resolve()
    if not vault.exists():
        raise SystemExit(f"Vault path does not exist: {vault}")

    target = vault / args.models_dir / args.model
    print("\nLocal Whisper setup")
    print("- After the model is downloaded, transcription can run locally for free.")
    print("- Your audio/video does not need to be sent to a third-party API.")
    print("- Model binaries stay local and should not be committed to git.\n")

    maybe_install_whisper_cpp(args.install_whisper_cpp)

    if target.exists():
        print(f"Model already exists: {target}")
        return 0

    if not args.yes and not ask_yes_no(f"Download {args.model} to {target}?", True):
        print("Skipped model download.")
        return 0

    download(MODEL_URLS[args.model], target)
    print(f"Model installed: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
