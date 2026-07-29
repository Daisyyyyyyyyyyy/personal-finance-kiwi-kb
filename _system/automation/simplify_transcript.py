#!/usr/bin/env python3
"""Create simplified-Chinese companion files for an existing machine transcript."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def convert_to_simplified(text: str) -> str:
    swift = shutil.which("swift")
    if not swift:
        raise RuntimeError("Swift is required for macOS Traditional-Simplified conversion but was not found.")
    command = [
        swift,
        "-e",
        (
            "import Foundation; "
            "let data = FileHandle.standardInput.readDataToEndOfFile(); "
            'let input = String(data: data, encoding: .utf8) ?? ""; '
            'let transform = StringTransform(rawValue: "Traditional-Simplified"); '
            "print(input.applyingTransform(transform, reverse: false) ?? input, terminator: \"\")"
        ),
    ]
    env = os.environ.copy()
    env.setdefault("CLANG_MODULE_CACHE_PATH", "/tmp/pfkb-clang-cache")
    result = subprocess.run(
        command,
        input=text,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Simplified Chinese conversion failed: {result.stderr.strip()}")
    return result.stdout


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("raw_dir", type=Path)
    args = parser.parse_args()

    raw_dir = args.raw_dir if args.raw_dir.is_absolute() else ROOT / args.raw_dir
    txt_path = raw_dir / "machine_transcript.txt"
    srt_path = raw_dir / "machine_transcript.srt"
    transcript_path = raw_dir / "transcript.md"
    if not txt_path.exists():
        raise RuntimeError(f"Missing {txt_path}")
    if not transcript_path.exists():
        raise RuntimeError(f"Missing {transcript_path}")

    simplified_txt = convert_to_simplified(read(txt_path))
    txt_out = raw_dir / "machine_transcript.simplified.txt"
    txt_out.write_text(simplified_txt, encoding="utf-8")

    if srt_path.exists():
        srt_out = raw_dir / "machine_transcript.simplified.srt"
        srt_out.write_text(convert_to_simplified(read(srt_path)), encoding="utf-8")

    md_out = raw_dir / "transcript.simplified.md"
    md_out.write_text(
        "\n".join(
            [
                "---",
                "type: transcript",
                "transcript_origin: machine_transcript_simplified_companion",
                "script: simplified",
                f"source_transcript: {transcript_path.name}",
                "---",
                "",
                "# Machine Transcript (Simplified Chinese)",
                "",
                simplified_txt,
                "",
            ]
        ),
        encoding="utf-8",
    )
    print(f"saved {md_out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
