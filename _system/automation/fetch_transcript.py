#!/usr/bin/env python3
"""Fetch transcript/caption material for approved source notes.

This script tries official/public transcript sources first:

1. YouTube official caption tracks via the timedtext endpoint.
2. Xiaoyuzhou public episode page metadata, including transcript presence flags.

It does not download audio/video and does not perform machine transcription.
When no official transcript is available, it marks the note as
`needs_transcription` so a separate user-approved transcription step can run.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import socket
import re
import sys
import urllib.parse
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SYSTEM = ROOT / "_system"
TRANSIENT_NETWORK_ERROR_MARKERS = (
    "nodename nor servname provided",
    "name or service not known",
    "temporary failure in name resolution",
    "network is unreachable",
    "connection timed out",
    "operation timed out",
    "timed out",
)


def today() -> str:
    return dt.date.today().isoformat()


def read_note(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_note(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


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


def append_section_note(content: str, heading: str, note: str) -> str:
    marker = f"## {heading}"
    stamp = f"\n\nTranscript fetch note ({today()}): {note}\n"
    idx = content.find(marker)
    if idx == -1:
        return content.rstrip() + f"\n\n## {heading}{stamp}\n"
    next_heading = content.find("\n## ", idx + len(marker))
    if next_heading == -1:
        return content.rstrip() + stamp
    return content[:next_heading].rstrip() + stamp + content[next_heading:]


def is_transient_network_error(exc: BaseException) -> bool:
    pending: list[BaseException] = [exc]
    seen: set[int] = set()
    while pending:
        current = pending.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        if isinstance(current, urllib.error.HTTPError):
            return False
        if isinstance(current, (socket.gaierror, TimeoutError, ConnectionError)):
            return True
        if isinstance(current, urllib.error.URLError):
            reason = current.reason
            if isinstance(reason, BaseException):
                pending.append(reason)
            elif any(marker in str(reason).lower() for marker in TRANSIENT_NETWORK_ERROR_MARKERS):
                return True
        if current.__cause__:
            pending.append(current.__cause__)
        if current.__context__:
            pending.append(current.__context__)
        if any(marker in str(current).lower() for marker in TRANSIENT_NETWORK_ERROR_MARKERS):
            return True
    return False


def request_text(url: str, headers: dict[str, str] | None = None) -> str:
    req = urllib.request.Request(
        url,
        headers=headers or {"User-Agent": "PersonalFinanceKnowledgeBase/0.1"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def youtube_video_id(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.hostname in {"youtu.be", "www.youtu.be"}:
        return parsed.path.strip("/")
    query = urllib.parse.parse_qs(parsed.query)
    return query.get("v", [""])[0]


def fetch_youtube_caption_tracks(video_id: str) -> list[dict[str, str]]:
    url = f"https://www.youtube.com/api/timedtext?type=list&v={urllib.parse.quote(video_id)}"
    xml_text = request_text(url)
    if not xml_text.strip():
        return fetch_youtube_caption_tracks_from_watch_page(video_id)
    root = ET.fromstring(xml_text)
    tracks = []
    for track in root.findall("track"):
        tracks.append(
            {
                "lang_code": track.attrib.get("lang_code", ""),
                "lang_original": track.attrib.get("lang_original", ""),
                "name": track.attrib.get("name", ""),
                "kind": track.attrib.get("kind", ""),
            }
        )
    return tracks


def extract_json_assignment(html_text: str, name: str) -> dict:
    marker = f"{name} = "
    start = html_text.find(marker)
    if start == -1:
        marker = f"var {name} = "
        start = html_text.find(marker)
    if start == -1:
        return {}
    start = html_text.find("{", start)
    if start == -1:
        return {}
    depth = 0
    in_string = False
    escape = False
    for index in range(start, len(html_text)):
        char = html_text[index]
        if escape:
            escape = False
            continue
        if char == "\\":
            escape = True
            continue
        if char == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return json.loads(html_text[start : index + 1])
    return {}


def fetch_youtube_caption_tracks_from_watch_page(video_id: str) -> list[dict[str, str]]:
    url = f"https://www.youtube.com/watch?v={urllib.parse.quote(video_id)}"
    html_text = request_text(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 PersonalFinanceKnowledgeBase/0.1",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        },
    )
    player = extract_json_assignment(html_text, "ytInitialPlayerResponse")
    caption_tracks = (
        player.get("captions", {})
        .get("playerCaptionsTracklistRenderer", {})
        .get("captionTracks", [])
    )
    tracks = []
    for track in caption_tracks:
        tracks.append(
            {
                "lang_code": track.get("languageCode", ""),
                "lang_original": track.get("name", {}).get("simpleText", ""),
                "name": track.get("name", {}).get("simpleText", ""),
                "kind": track.get("kind", ""),
                "base_url": track.get("baseUrl", ""),
            }
        )
    return tracks


def select_caption_track(tracks: list[dict[str, str]]) -> dict[str, str] | None:
    if not tracks:
        return None
    preferred = ["zh-Hans", "zh-Hant", "zh-CN", "zh", "en"]
    for lang in preferred:
        for track in tracks:
            if track["lang_code"] == lang:
                return track
    return tracks[0]


def fetch_youtube_caption(video_id: str, track: dict[str, str]) -> str:
    if track.get("base_url"):
        url = track["base_url"]
        separator = "&" if "?" in url else "?"
        url = f"{url}{separator}fmt=srv3"
    else:
        params = {
            "v": video_id,
            "lang": track["lang_code"],
            "fmt": "srv3",
        }
        if track.get("name"):
            params["name"] = track["name"]
        if track.get("kind"):
            params["kind"] = track["kind"]
        url = "https://www.youtube.com/api/timedtext?" + urllib.parse.urlencode(params)
    xml_text = request_text(url)
    if not xml_text.strip():
        return ""
    root = ET.fromstring(xml_text)
    rows = []
    for elem in root.iter():
        if elem.tag not in {"text", "p"}:
            continue
        start = elem.attrib.get("start") or elem.attrib.get("t") or ""
        dur = elem.attrib.get("dur") or elem.attrib.get("d") or ""
        body = "".join(elem.itertext()).strip()
        body = html.unescape(body)
        rows.append(f"- start={start} dur={dur}: {body}")
    return "\n".join(rows).strip()


def fetch_youtube(note_path: Path, content: str, output_dir: Path) -> tuple[str, str]:
    url = frontmatter_value(content, "url")
    video_id = youtube_video_id(url)
    if not video_id:
        return content, "no YouTube video id found"
    tracks = fetch_youtube_caption_tracks(video_id)
    if not tracks:
        content = set_frontmatter_value(content, "transcript_status", "needs_transcription")
        content = set_frontmatter_value(content, "raw_completeness", "metadata_needs_transcript")
        content = append_section_note(
            content,
            "Transcript / Raw Notes",
            "No official YouTube caption tracks were returned by the public timedtext endpoint. Marked as `needs_transcription`.",
        )
        return content, "no official caption tracks"
    track = select_caption_track(tracks)
    if track is None:
        return content, "no selectable caption track"
    caption_text = fetch_youtube_caption(video_id, track)
    if not caption_text:
        return content, "caption track existed but returned empty content"
    output_dir.mkdir(parents=True, exist_ok=True)
    transcript_path = output_dir / "transcript.md"
    transcript_path.write_text(
        "\n".join(
            [
                "---",
                "type: transcript",
                "source_type: youtube",
                f"title: {frontmatter_value(content, 'title')}",
                f"source_note: {note_path.as_posix()}",
                f"url: {url}",
                f"video_id: {video_id}",
                f"lang_code: {track['lang_code']}",
                f"created: {today()}",
                "transcript_origin: official_caption",
                "---",
                "",
                f"# Transcript: {frontmatter_value(content, 'title')}",
                "",
                caption_text,
                "",
            ]
        ),
        encoding="utf-8",
    )
    content = set_frontmatter_value(content, "transcript_status", "official_caption")
    content = set_frontmatter_value(content, "raw_completeness", "official_caption")
    content = append_section_note(
        content,
        "Transcript / Raw Notes",
        f"Official YouTube captions saved to `{transcript_path.relative_to(ROOT)}`.",
    )
    return content, f"saved official caption {transcript_path.relative_to(ROOT)}"


def extract_next_data(html_text: str) -> dict:
    match = re.search(
        r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
        html_text,
        flags=re.S,
    )
    if not match:
        return {}
    return json.loads(html.unescape(match.group(1)))


def fetch_xiaoyuzhou(note_path: Path, content: str, output_dir: Path) -> tuple[str, str]:
    url = frontmatter_value(content, "url")
    html_text = request_text(url)
    data = extract_next_data(html_text)
    page_props = data.get("props", {}).get("pageProps", {})
    episode = page_props.get("episode", {})
    transcript = episode.get("transcript")
    transcript_media_id = episode.get("transcriptMediaId")
    media = episode.get("media", {})
    media_url = media.get("source", {}).get("url") or episode.get("enclosure", {}).get("url")

    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = output_dir / "transcript_probe.json"
    metadata_path.write_text(
        json.dumps(
            {
                "url": url,
                "checked": today(),
                "transcript": transcript,
                "transcriptMediaId": transcript_media_id,
                "media_url": media_url,
                "note": "Xiaoyuzhou page exposes transcript metadata but not transcript text in the public HTML.",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    if transcript or transcript_media_id:
        content = set_frontmatter_value(content, "transcript_status", "official_transcript_metadata_found")
        content = set_frontmatter_value(content, "raw_completeness", "needs_transcription")
        content = append_section_note(
            content,
            "Transcript / Raw Notes",
            f"Xiaoyuzhou page exposes transcript metadata (`transcriptMediaId`) but not transcript text in public HTML. Probe saved to `{metadata_path.relative_to(ROOT)}`. Marked as `needs_transcription` unless a transcript API is added.",
        )
        return content, f"transcript metadata found {metadata_path.relative_to(ROOT)}"
    content = set_frontmatter_value(content, "transcript_status", "needs_transcription")
    content = set_frontmatter_value(content, "raw_completeness", "metadata_needs_transcript")
    content = append_section_note(
        content,
        "Transcript / Raw Notes",
        f"No public Xiaoyuzhou transcript text was found. Probe saved to `{metadata_path.relative_to(ROOT)}`.",
    )
    return content, "no public transcript text found"


def default_output_dir(note_path: Path, source_type: str) -> Path:
    stem = note_path.stem
    if source_type == "youtube":
        return SYSTEM / "raw" / "youtube" / stem
    if source_type == "podcast":
        return SYSTEM / "raw" / "podcasts" / stem
    return SYSTEM / "raw" / "manual" / stem


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("note", type=Path, help="Inbox source note to process.")
    parser.add_argument("--write", action="store_true", help="Write note updates and transcript files.")
    args = parser.parse_args()

    note_path = args.note if args.note.is_absolute() else ROOT / args.note
    content = read_note(note_path)
    source_type = frontmatter_value(content, "source_type")
    output_dir = default_output_dir(note_path, source_type)

    try:
        if source_type == "youtube":
            new_content, result = fetch_youtube(note_path, content, output_dir)
        elif source_type == "podcast":
            new_content, result = fetch_xiaoyuzhou(note_path, content, output_dir)
        else:
            print(f"unsupported source_type: {source_type}", file=sys.stderr)
            return 2
    except Exception as exc:
        if not is_transient_network_error(exc):
            raise
        new_content = set_frontmatter_value(content, "transcript_status", "transcript_fetch_deferred")
        new_content = set_frontmatter_value(new_content, "raw_completeness", "metadata_needs_transcript")
        new_content = append_section_note(
            new_content,
            "Transcript / Raw Notes",
            "Official transcript fetch deferred because the network was unavailable.",
        )
        result = "transcript fetch deferred: network unavailable"

    if args.write:
        write_note(note_path, new_content)
    print(result)
    if not args.write:
        print("dry run only; pass --write to update files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
