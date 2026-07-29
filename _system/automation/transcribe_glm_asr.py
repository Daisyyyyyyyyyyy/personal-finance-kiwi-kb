#!/usr/bin/env python3
"""Transcribe raw audio with GLM-ASR-2512.

GLM-ASR-2512 currently accepts short audio files, so this script:

1. Uses an existing `audio.wav` under the source raw folder, or converts a local
   `audio.m4a`/`audio.mp3`/`audio.flac` to 16 kHz WAV with `afconvert`.
2. Splits the WAV into <= 30 second chunks.
3. Optionally probes candidate chunk sizes from longest to shortest.
4. Calls the GLM audio transcription endpoint for each chunk.
5. Writes `transcript.md` back into the raw source folder.

Set the API key in `.env` or the environment:

```sh
echo 'GLM_API_KEY="..."' > .env
# or
export GLM_API_KEY="..."
```
"""

from __future__ import annotations

import argparse
import audioop
import json
import os
import re
import shlex
import shutil
import subprocess
import struct
import sys
import time
import urllib.request
import urllib.error
import uuid
import wave
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SYSTEM = ROOT / "_system"
GLM_ENDPOINT = "https://open.bigmodel.cn/api/paas/v4/audio/transcriptions"


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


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
    stamp = f"\n\nGLM-ASR note: {note}\n"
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


def convert_to_wav(source_audio: Path, wav_path: Path) -> None:
    if wav_path.exists():
        return
    afconvert = shutil.which("afconvert")
    if not afconvert:
        raise RuntimeError("afconvert not found. On macOS this should be available by default.")
    subprocess.run(
        [afconvert, "-f", "WAVE", "-d", "LEI16@16000", str(source_audio), str(wav_path)],
        check=True,
    )


def find_or_create_wav(out_dir: Path) -> Path:
    wav = out_dir / "audio.wav"
    if wav.exists():
        return wav
    for pattern in ["audio.m4a", "audio.mp3", "audio.flac", "audio.wav"]:
        candidate = out_dir / pattern
        if candidate.exists():
            convert_to_wav(candidate, wav)
            return wav
    raise RuntimeError(f"No local audio found in {out_dir}. Download audio first.")


def split_wav(wav_path: Path, chunks_dir: Path, chunk_seconds: int, mono: bool) -> list[Path]:
    chunks_dir.mkdir(parents=True, exist_ok=True)
    try:
        return split_wav_stdlib(wav_path, chunks_dir, chunk_seconds, mono)
    except wave.Error:
        return split_wav_pcm_riff(wav_path, chunks_dir, chunk_seconds, mono)


def split_wav_stdlib(wav_path: Path, chunks_dir: Path, chunk_seconds: int, mono: bool) -> list[Path]:
    chunk_paths = []
    with wave.open(str(wav_path), "rb") as reader:
        channels = reader.getnchannels()
        sample_width = reader.getsampwidth()
        frame_rate = reader.getframerate()
        frames_per_chunk = frame_rate * chunk_seconds
        index = 0
        while True:
            frames = reader.readframes(frames_per_chunk)
            if not frames:
                break
            write_channels = channels
            write_frames = frames
            if mono and channels == 2:
                write_frames = audioop.tomono(frames, sample_width, 0.5, 0.5)
                write_channels = 1
            chunk_path = chunks_dir / f"chunk-{index:04d}.wav"
            if not chunk_path.exists():
                with wave.open(str(chunk_path), "wb") as writer:
                    writer.setnchannels(write_channels)
                    writer.setsampwidth(sample_width)
                    writer.setframerate(frame_rate)
                    writer.writeframes(write_frames)
            chunk_paths.append(chunk_path)
            index += 1
    return chunk_paths


def split_wav_pcm_riff(wav_path: Path, chunks_dir: Path, chunk_seconds: int, mono: bool) -> list[Path]:
    data = wav_path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise RuntimeError(f"Unsupported audio file: {wav_path}")

    pos = 12
    channels = sample_width = frame_rate = block_align = None
    data_offset = data_size = None
    while pos + 8 <= len(data):
        chunk_id = data[pos : pos + 4]
        chunk_size = struct.unpack_from("<I", data, pos + 4)[0]
        chunk_start = pos + 8
        chunk_end = chunk_start + chunk_size
        if chunk_id == b"fmt ":
            format_tag, channels, frame_rate, _byte_rate, block_align, bits_per_sample = struct.unpack_from(
                "<HHIIHH", data, chunk_start
            )
            if format_tag not in {1, 65534}:
                raise RuntimeError(f"Unsupported WAV format tag: {format_tag}")
            sample_width = bits_per_sample // 8
        elif chunk_id == b"data":
            data_offset = chunk_start
            data_size = chunk_size
            break
        pos = chunk_end + (chunk_size % 2)

    if None in {channels, sample_width, frame_rate, block_align, data_offset, data_size}:
        raise RuntimeError(f"Incomplete WAV metadata: {wav_path}")

    frames_per_chunk = frame_rate * chunk_seconds
    bytes_per_chunk = frames_per_chunk * block_align
    pcm = data[data_offset : data_offset + data_size]
    chunk_paths = []
    for index, start in enumerate(range(0, len(pcm), bytes_per_chunk)):
        frames = pcm[start : start + bytes_per_chunk]
        if not frames:
            break
        write_channels = channels
        write_frames = frames
        if mono and channels == 2:
            write_frames = audioop.tomono(frames, sample_width, 0.5, 0.5)
            write_channels = 1
        chunk_path = chunks_dir / f"chunk-{index:04d}.wav"
        if not chunk_path.exists():
            with wave.open(str(chunk_path), "wb") as writer:
                writer.setnchannels(write_channels)
                writer.setsampwidth(sample_width)
                writer.setframerate(frame_rate)
                writer.writeframes(write_frames)
        chunk_paths.append(chunk_path)
    return chunk_paths


def multipart_body(fields: dict[str, str], file_field: str, file_path: Path) -> tuple[bytes, str]:
    boundary = f"----pfkb-{uuid.uuid4().hex}"
    parts: list[bytes] = []
    for name, value in fields.items():
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
                f"{value}\r\n"
            ).encode("utf-8")
        )
    file_bytes = file_path.read_bytes()
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'
            "Content-Type: audio/wav\r\n\r\n"
        ).encode("utf-8")
        + file_bytes
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), boundary


def extract_text(response: dict) -> str:
    for key in ["text", "content", "result"]:
        value = response.get(key)
        if isinstance(value, str):
            return value
        if isinstance(value, dict) and isinstance(value.get("text"), str):
            return value["text"]
    choices = response.get("choices")
    if isinstance(choices, list) and choices:
        first = choices[0]
        if isinstance(first, dict):
            message = first.get("message", {})
            if isinstance(message, dict) and isinstance(message.get("content"), str):
                return message["content"]
            if isinstance(first.get("text"), str):
                return first["text"]
    return json.dumps(response, ensure_ascii=False)


def parse_chunk_candidates(raw_value: str) -> list[int]:
    candidates = []
    for part in raw_value.split(","):
        value = int(part.strip())
        if value <= 0 or value > 30:
            raise RuntimeError("GLM-ASR-2512 supports 1-30 seconds per request.")
        if value not in candidates:
            candidates.append(value)
    if not candidates:
        raise RuntimeError("At least one chunk candidate is required.")
    return candidates


def transcribe_chunk(api_key: str, chunk_path: Path, model: str, timeout: int, connect_timeout: int) -> str:
    return transcribe_chunk_curl(api_key, chunk_path, model, timeout, connect_timeout)


def transcribe_chunk_urllib(api_key: str, chunk_path: Path, model: str, timeout: int) -> str:
    body, boundary = multipart_body(
        {"model": model, "stream": "false"},
        "file",
        chunk_path,
    )
    request = urllib.request.Request(
        GLM_ENDPOINT,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GLM-ASR HTTP {error.code}: {body}") from error
    return extract_text(json.loads(payload))


def transcribe_chunk_curl(api_key: str, chunk_path: Path, model: str, timeout: int, connect_timeout: int) -> str:
    command = " ".join(
        [
            "curl",
            "--silent",
            "--show-error",
            f"--connect-timeout {int(connect_timeout)}",
            f"--max-time {int(timeout)}",
            "--request POST",
            f"--url {shlex.quote(GLM_ENDPOINT)}",
            '--header "Authorization: Bearer $GLM_API_KEY"',
            f"--form model={shlex.quote(model)}",
            "--form stream=false",
            f"--form file=@{shlex.quote(str(chunk_path))}\\;type=audio/wav",
        ]
    )
    env = os.environ.copy()
    env["GLM_API_KEY"] = api_key
    result = subprocess.run(
        ["zsh", "-lc", command],
        cwd=ROOT,
        env=env,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode != 0:
        raise RuntimeError(f"GLM-ASR curl failed ({result.returncode}): {result.stderr.strip()}")
    payload = result.stdout.strip()
    if not payload:
        raise RuntimeError("GLM-ASR returned an empty response.")
    return extract_text(json.loads(payload))


def cached_or_transcribe(
    *,
    api_key: str,
    chunk: Path,
    cache_dir: Path,
    model: str,
    timeout: int,
    connect_timeout: int,
    retries: int,
    retry_sleep: float,
    fail_fast: bool,
    retry_errors: bool,
    label: str,
) -> tuple[str, bool]:
    cache_path = cache_dir / f"{chunk.stem}.txt"
    error_path = cache_dir / f"{chunk.stem}.error.txt"
    if cache_path.exists():
        print(f"using cached {label} {chunk.name}")
        return cache_path.read_text(encoding="utf-8"), True
    if error_path.exists() and not retry_errors:
        print(f"using cached error {label} {chunk.name}")
        error_text = error_path.read_text(encoding="utf-8").strip()
        return f"[TRANSCRIPTION_FAILED: {error_text}]", False

    print(f"transcribing {label} {chunk.name}", flush=True)
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            text = transcribe_chunk(api_key, chunk, model, timeout, connect_timeout)
            cache_path.write_text(text, encoding="utf-8")
            if error_path.exists():
                error_path.unlink()
            return text, True
        except Exception as error:
            last_error = error
            if attempt >= retries:
                if fail_fast:
                    raise
                error_path.write_text(str(error), encoding="utf-8")
                return f"[TRANSCRIPTION_FAILED: {error}]", False
            print(f"retrying {chunk.name} after error: {error}", flush=True)
            time.sleep(retry_sleep)

    if last_error is None:
        raise RuntimeError(f"Unexpected GLM-ASR failure for {chunk}")
    raise last_error


def probe_candidate(
    *,
    api_key: str,
    chunks: list[Path],
    cache_dir: Path,
    model: str,
    timeout: int,
    connect_timeout: int,
    retries: int,
    retry_sleep: float,
    fail_fast: bool,
    retry_errors: bool,
    probe_chunks: int,
) -> tuple[int, int, float]:
    sample = chunks[:probe_chunks]
    if not sample:
        return 0, 0, 0.0
    started = time.monotonic()
    successes = 0
    failures = 0
    for index, chunk in enumerate(sample):
        _text, ok = cached_or_transcribe(
            api_key=api_key,
            chunk=chunk,
            cache_dir=cache_dir,
            model=model,
            timeout=timeout,
            connect_timeout=connect_timeout,
            retries=retries,
            retry_sleep=retry_sleep,
            fail_fast=fail_fast,
            retry_errors=retry_errors,
            label=f"probe {index + 1}/{len(sample)}",
        )
        if ok:
            successes += 1
        else:
            failures += 1
    elapsed = time.monotonic() - started
    return successes, failures, elapsed


def select_chunk_seconds(
    *,
    api_key: str,
    wav_path: Path,
    out_dir: Path,
    candidates: list[int],
    mono: bool,
    channel_suffix: str,
    model: str,
    timeout: int,
    connect_timeout: int,
    retries: int,
    retry_sleep: float,
    fail_fast: bool,
    retry_errors: bool,
    probe_chunks: int,
    max_probe_failures: int,
) -> tuple[int, list[Path]]:
    for chunk_seconds in candidates:
        chunks_dir = out_dir / f"glm_chunks_{chunk_seconds}s_{channel_suffix}"
        cache_dir = out_dir / f"glm_results_{chunk_seconds}s_{channel_suffix}"
        chunks = split_wav(wav_path, chunks_dir, chunk_seconds, mono)
        cache_dir.mkdir(parents=True, exist_ok=True)
        successes, failures, elapsed = probe_candidate(
            api_key=api_key,
            chunks=chunks,
            cache_dir=cache_dir,
            model=model,
            timeout=timeout,
            connect_timeout=connect_timeout,
            retries=retries,
            retry_sleep=retry_sleep,
            fail_fast=fail_fast,
            retry_errors=retry_errors,
            probe_chunks=min(probe_chunks, len(chunks)),
        )
        print(
            f"probe result {chunk_seconds}s: {successes} ok, {failures} failed, {elapsed:.1f}s elapsed",
            flush=True,
        )
        if failures <= max_probe_failures:
            return chunk_seconds, chunks
    raise RuntimeError("All GLM-ASR chunk-size probes failed. Try local transcription or a longer timeout.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("note", type=Path)
    parser.add_argument("--model", default="glm-asr-2512")
    parser.add_argument("--chunk-seconds", type=int, default=0, help="0 means auto-probe chunk sizes.")
    parser.add_argument("--chunk-candidates", default="30,25,20,15,10,5")
    parser.add_argument("--probe-chunks", type=int, default=2, help="Chunks to test before selecting an auto size.")
    parser.add_argument("--max-probe-failures", type=int, default=0)
    parser.add_argument("--probe-only", action="store_true", help="Select a chunk size and stop before full transcription.")
    parser.add_argument("--max-chunks", type=int, default=0, help="For testing; 0 means all chunks.")
    parser.add_argument("--sleep", type=float, default=0.2, help="Seconds between API calls.")
    parser.add_argument("--timeout", type=int, default=35, help="HTTP max-time per chunk in seconds.")
    parser.add_argument("--connect-timeout", type=int, default=8, help="HTTP connection timeout per chunk in seconds.")
    parser.add_argument("--retries", type=int, default=1, help="Retries per chunk before failing.")
    parser.add_argument("--retry-sleep", type=float, default=2.0, help="Seconds to wait before retrying a chunk.")
    parser.add_argument("--fail-fast", action="store_true", help="Stop when a chunk fails after retries.")
    parser.add_argument("--retry-errors", action="store_true", help="Retry chunks with cached .error.txt files.")
    parser.add_argument("--stereo", action="store_true", help="Keep stereo chunks. Default is mono.")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    load_env_file(ROOT / ".env")
    api_key = os.environ.get("GLM_API_KEY")
    if not api_key:
        raise RuntimeError("Set GLM_API_KEY in `.env` or the environment.")
    if args.chunk_seconds > 30:
        raise RuntimeError("GLM-ASR-2512 supports audio duration <= 30 seconds per request.")
    if args.timeout <= 0 or args.connect_timeout <= 0:
        raise RuntimeError("Timeout values must be positive.")

    note_path = args.note if args.note.is_absolute() else ROOT / args.note
    content = note_path.read_text(encoding="utf-8")
    source_type = frontmatter_value(content, "source_type")
    out_dir = output_dir(note_path, source_type)
    wav_path = find_or_create_wav(out_dir)
    channel_suffix = "stereo" if args.stereo else "mono"
    if args.chunk_seconds:
        chunk_seconds = args.chunk_seconds
        chunks = split_wav(
            wav_path,
            out_dir / f"glm_chunks_{chunk_seconds}s_{channel_suffix}",
            chunk_seconds,
            not args.stereo,
        )
    else:
        chunk_seconds, chunks = select_chunk_seconds(
            api_key=api_key,
            wav_path=wav_path,
            out_dir=out_dir,
            candidates=parse_chunk_candidates(args.chunk_candidates),
            mono=not args.stereo,
            channel_suffix=channel_suffix,
            model=args.model,
            timeout=args.timeout,
            connect_timeout=args.connect_timeout,
            retries=args.retries,
            retry_sleep=args.retry_sleep,
            fail_fast=args.fail_fast,
            retry_errors=args.retry_errors,
            probe_chunks=args.probe_chunks,
            max_probe_failures=args.max_probe_failures,
        )
    if args.probe_only:
        print(f"selected chunk_seconds={chunk_seconds}; probe-only mode stopped before full transcription")
        return 0
    if args.max_chunks:
        chunks = chunks[: args.max_chunks]

    rows = []
    cache_dir = out_dir / f"glm_results_{chunk_seconds}s_{channel_suffix}"
    cache_dir.mkdir(parents=True, exist_ok=True)
    for index, chunk in enumerate(chunks):
        text, _ok = cached_or_transcribe(
            api_key=api_key,
            chunk=chunk,
            cache_dir=cache_dir,
            model=args.model,
            timeout=args.timeout,
            connect_timeout=args.connect_timeout,
            retries=args.retries,
            retry_sleep=args.retry_sleep,
            fail_fast=args.fail_fast,
            retry_errors=args.retry_errors,
            label=f"{index + 1}/{len(chunks)}",
        )
        start = index * chunk_seconds
        rows.append(f"## {start:05d}s\n\n{text.strip()}\n")
        time.sleep(args.sleep)

    is_partial = args.max_chunks > 0
    transcript_path = out_dir / ("transcript.partial.md" if is_partial else "transcript.md")
    transcript_path.write_text(
        "\n".join(
            [
                "---",
                "type: transcript",
                f"transcript_origin: {'glm_asr_partial' if is_partial else 'glm_asr'}",
                f"model: {args.model}",
                f"chunk_seconds: {chunk_seconds}",
                f"source_note: {note_path.relative_to(ROOT)}",
                f"partial: {str(is_partial).lower()}",
                "---",
                "",
                f"# GLM-ASR Transcript: {frontmatter_value(content, 'title')}",
                "",
                *rows,
            ]
        ),
        encoding="utf-8",
    )

    if args.write:
        if is_partial:
            content = set_frontmatter_value(content, "transcript_status", "glm_asr_partial")
            content = set_frontmatter_value(content, "raw_completeness", "needs_full_transcript")
            content = append_note(content, f"GLM-ASR partial test saved to `{transcript_path.relative_to(ROOT)}`.")
        else:
            content = set_frontmatter_value(content, "transcript_status", "glm_asr")
            content = set_frontmatter_value(content, "raw_completeness", "machine_transcript")
            content = append_note(content, f"GLM-ASR transcript saved to `{transcript_path.relative_to(ROOT)}`.")
        note_path.write_text(content, encoding="utf-8")

    print(f"saved {transcript_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
