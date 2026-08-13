#!/usr/bin/env python3
"""Create machine transcripts for source notes that need transcription.

This script is intentionally explicit and local-first:

- Podcast audio is downloaded only from RSS/page-exposed media URLs.
- YouTube audio is downloaded through yt-dlp from PATH, the optional bundled
  binary, or the vault-local Python dependency directory.
- Audio is converted to 16 kHz WAV with ffmpeg, with macOS `afconvert` as a
  fallback.
- Transcription is run with local `whisper-cpp` (`whisper-cli`).

Required external tools:

- yt-dlp and ffmpeg, installable into the vault with
  `_system/automation/install_media_tools.py`.
- `whisper-cli` from Homebrew `whisper-cpp`.
- a local whisper.cpp model, configured with `--model`.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SYSTEM = ROOT / "_system"
YTDLP = SYSTEM / "automation" / "bin" / "yt-dlp"
DEFAULT_SIMPLIFIED_PROMPT = ""
VENDOR = SYSTEM / "automation" / ".vendor"


def run(cmd: list[str], cwd: Path = ROOT) -> None:
    print("+ " + " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def frontmatter_value(content: str, key: str) -> str:
    pattern = re.compile(rf"^{re.escape(key)}:\s*(.*)$", re.M)
    match = pattern.search(content)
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


def append_note(content: str, note: str) -> str:
    marker = "## Transcript / Raw Notes"
    stamp = f"\n\nMachine transcription note: {note}\n"
    idx = content.find(marker)
    if idx == -1:
        return content.rstrip() + f"\n\n{marker}{stamp}\n"
    next_heading = content.find("\n## ", idx + len(marker))
    if next_heading == -1:
        return content.rstrip() + stamp
    return content[:next_heading].rstrip() + stamp + content[next_heading:]


def output_dir(note_path: Path, source_type: str) -> Path:
    if source_type == "youtube":
        return SYSTEM / "raw" / "youtube" / note_path.stem
    if source_type == "podcast":
        return SYSTEM / "raw" / "podcasts" / note_path.stem
    return SYSTEM / "raw" / "manual" / note_path.stem


def download_url(url: str, dest: Path) -> None:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "PersonalFinanceKnowledgeBase/0.1"},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        dest.write_bytes(response.read())


def media_url_from_probe(out_dir: Path) -> str:
    probe = out_dir / "transcript_probe.json"
    if not probe.exists():
        return ""
    data = json.loads(probe.read_text(encoding="utf-8"))
    return data.get("media_url", "")


def add_vendor_to_path() -> None:
    vendor = str(VENDOR)
    if vendor not in sys.path:
        sys.path.insert(0, vendor)


def ffmpeg_executable() -> str:
    executable = shutil.which("ffmpeg")
    if executable:
        return executable
    add_vendor_to_path()
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as error:
        raise RuntimeError(
            "ffmpeg is missing. Run `_system/automation/install_media_tools.py`."
        ) from error


def download_podcast_audio(content: str, out_dir: Path) -> Path:
    media_url = media_url_from_probe(out_dir)
    if not media_url:
        media_url = frontmatter_value(content, "media_url")
    if not media_url:
        raise RuntimeError("No podcast media URL found. Run fetch_transcript.py first or add media_url.")
    suffix = Path(media_url.split("?", 1)[0]).suffix or ".m4a"
    audio_path = out_dir / f"audio{suffix}"
    if not audio_path.exists():
        download_url(media_url, audio_path)
    return audio_path


def download_youtube_audio(content: str, out_dir: Path) -> Path:
    for suffix in [".wav", ".webm", ".m4a", ".mp3", ".flac"]:
        existing = out_dir / f"audio{suffix}"
        if existing.exists():
            return existing
    url = frontmatter_value(content, "url")
    if not url:
        raise RuntimeError("YouTube source note does not contain a URL.")
    template = str(out_dir / "audio.%(ext)s")
    ytdlp_command = str(YTDLP) if YTDLP.exists() else shutil.which("yt-dlp")
    if ytdlp_command:
        run(
            [
                ytdlp_command,
                "--no-playlist",
                "--format",
                "bestaudio[ext=m4a]/bestaudio[ext=mp3]/bestaudio",
                "--output",
                template,
                url,
            ]
        )
    else:
        add_vendor_to_path()
        try:
            import yt_dlp
        except ImportError as error:
            raise RuntimeError(
                "yt-dlp is missing. Run `_system/automation/install_media_tools.py`."
            ) from error
        options = {
            "noplaylist": True,
            "format": "bestaudio[ext=m4a]/bestaudio[ext=mp3]/bestaudio",
            "outtmpl": template,
            "quiet": False,
        }
        with yt_dlp.YoutubeDL(options) as downloader:
            result = downloader.download([url])
        if result != 0:
            raise RuntimeError(f"yt-dlp failed with exit status {result}.")
    for suffix in [".m4a", ".mp3", ".flac", ".wav", ".webm"]:
        candidate = out_dir / f"audio{suffix}"
        if candidate.exists():
            return candidate
    raise RuntimeError("yt-dlp did not produce an audio file.")


def convert_to_wav(audio_path: Path, wav_path: Path) -> None:
    if wav_path.exists():
        return
    try:
        ffmpeg = ffmpeg_executable()
    except RuntimeError:
        ffmpeg = ""
    if ffmpeg:
        run(
            [
                ffmpeg,
                "-y",
                "-i",
                str(audio_path),
                "-vn",
                "-ar",
                "16000",
                "-ac",
                "1",
                "-c:a",
                "pcm_s16le",
                str(wav_path),
            ]
        )
        return
    afconvert = shutil.which("afconvert")
    if not afconvert:
        raise RuntimeError(
            "No audio converter found. Run `_system/automation/install_media_tools.py`."
        )
    run([afconvert, "-f", "WAVE", "-d", "LEI16@16000", str(audio_path), str(wav_path)])


def convert_to_simplified(text: str) -> str:
    add_vendor_to_path()
    try:
        from opencc import OpenCC

        return OpenCC("t2s").convert(text)
    except ImportError:
        pass
    swift = shutil.which("swift")
    if not swift:
        raise RuntimeError(
            "Simplified Chinese conversion is missing. Run "
            "`_system/automation/install_media_tools.py`, or use `--script original`."
        )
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


def normalize_script(text: str, script: str) -> str:
    if script == "original":
        return text
    if script == "simplified":
        return convert_to_simplified(text)
    raise RuntimeError(f"Unsupported script: {script}")


def transcribe(
    wav_path: Path,
    model: Path,
    out_dir: Path,
    language: str,
    use_gpu: bool,
    script: str,
    prompt: str,
    diarize: bool,
    tinydiarize: bool,
    threads: int,
    write_srt: bool,
) -> Path:
    whisper = shutil.which("whisper-cli") or shutil.which("main")
    if not whisper:
        raise RuntimeError("whisper-cli not found. Install Homebrew package `whisper-cpp`.")
    if not model.exists():
        raise RuntimeError(f"Whisper model not found: {model}")
    out_base = out_dir / "machine_transcript"
    cmd = [
        whisper,
        *([] if use_gpu else ["-ng"]),
        "-t",
        str(threads),
        "-m",
        str(model),
        "-f",
        str(wav_path),
        "-l",
        language,
        *(
            [
                "--prompt",
                prompt,
                "--carry-initial-prompt",
            ]
            if prompt
            else []
        ),
        *(["-di"] if diarize else []),
        *(["-tdrz"] if tinydiarize else []),
        "-otxt",
        *(["-osrt"] if write_srt else []),
        "-of",
        str(out_base),
    ]
    run(cmd)
    transcript_txt = out_base.with_suffix(".txt")
    if not transcript_txt.exists():
        raise RuntimeError("whisper-cli did not produce transcript txt.")
    transcript_text = normalize_script(transcript_txt.read_text(encoding="utf-8", errors="replace"), script)
    transcript_txt.write_text(transcript_text, encoding="utf-8")
    transcript_srt = out_base.with_suffix(".srt")
    if write_srt and transcript_srt.exists():
        transcript_srt.write_text(
            normalize_script(transcript_srt.read_text(encoding="utf-8", errors="replace"), script),
            encoding="utf-8",
        )
    transcript_md = out_dir / "transcript.md"
    transcript_md.write_text(
        "\n".join(
            [
                "---",
                "type: transcript",
                "transcript_origin: machine_transcript",
                f"model: {model.name}",
                f"language: {language}",
                f"script: {script}",
                f"whisper_backend: {'gpu' if use_gpu else 'cpu'}",
                f"speaker_diarization: {'tinydiarize' if tinydiarize else 'stereo_diarize' if diarize else 'none'}",
                f"audio: {wav_path.name}",
                "---",
                "",
                "# Machine Transcript",
                "",
                transcript_text,
                "",
            ]
        ),
        encoding="utf-8",
    )
    return transcript_md


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("note", type=Path)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--language", default="zh")
    parser.add_argument("--script", choices=["simplified", "original"], default="simplified")
    parser.add_argument("--prompt", default=DEFAULT_SIMPLIFIED_PROMPT)
    backend = parser.add_mutually_exclusive_group()
    backend.add_argument(
        "--gpu",
        dest="use_gpu",
        action="store_true",
        help="Use the whisper.cpp GPU backend (default; retained for command compatibility).",
    )
    backend.add_argument(
        "--cpu",
        dest="use_gpu",
        action="store_false",
        help="Disable GPU acceleration and force CPU decoding.",
    )
    parser.set_defaults(use_gpu=True)
    parser.add_argument(
        "--threads",
        type=int,
        default=min(os.cpu_count() or 4, 8),
        help="CPU threads used to assist decoding.",
    )
    parser.add_argument(
        "--srt",
        action="store_true",
        help="Also save an SRT subtitle file. Off by default; transcript.md is always saved.",
    )
    parser.add_argument("--diarize", action="store_true", help="Use whisper.cpp stereo diarization when speakers are separated by channel.")
    parser.add_argument("--tinydiarize", action="store_true", help="Use whisper.cpp tinydiarize if the selected model supports it.")
    parser.add_argument("--write", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()

    note_path = args.note if args.note.is_absolute() else ROOT / args.note
    content = note_path.read_text(encoding="utf-8")
    source_type = frontmatter_value(content, "source_type")
    out_dir = output_dir(note_path, source_type)
    out_dir.mkdir(parents=True, exist_ok=True)

    if source_type == "podcast":
        audio_path = download_podcast_audio(content, out_dir)
    elif source_type == "youtube":
        audio_path = download_youtube_audio(content, out_dir)
    else:
        raise RuntimeError(f"Unsupported source type: {source_type}")

    wav_path = out_dir / "audio.wav"
    convert_to_wav(audio_path, wav_path)
    started = time.monotonic()
    transcript_path = transcribe(
        wav_path,
        args.model,
        out_dir,
        args.language,
        args.use_gpu,
        args.script,
        args.prompt,
        args.diarize,
        args.tinydiarize,
        args.threads,
        args.srt,
    )
    elapsed_seconds = round(time.monotonic() - started, 1)

    if args.write:
        content = set_frontmatter_value(content, "transcript_status", "machine_transcript")
        content = set_frontmatter_value(content, "raw_completeness", "machine_transcript")
        content = append_note(
            content,
            f"Machine transcript saved to `{transcript_path.relative_to(ROOT)}` "
            f"in {elapsed_seconds}s using {'GPU' if args.use_gpu else 'CPU'} with {args.threads} threads.",
        )
        note_path.write_text(content, encoding="utf-8")

    print(f"saved {transcript_path.relative_to(ROOT)} in {elapsed_seconds}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
