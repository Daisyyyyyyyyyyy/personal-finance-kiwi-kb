#!/usr/bin/env python3
"""Check approved RSS/YouTube feeds and create Obsidian inbox notes.

This watcher only fetches public feed metadata. The daily intake orchestrator
handles official transcripts and approved local transcription.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import os
import re
import socket
import sys
import textwrap
import time
import urllib.error
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SYSTEM = ROOT / "_system"
CONFIG = SYSTEM / "automation" / "sources.json"
INBOX = SYSTEM / "inbox"


ATOM = "{http://www.w3.org/2005/Atom}"
MEDIA = "{http://search.yahoo.com/mrss/}"
ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
BILIBILI_NAV_API = "https://api.bilibili.com/x/web-interface/nav"
BILIBILI_SPI_API = "https://api.bilibili.com/x/frontend/finger/spi"
BILIBILI_WBI_API = "https://api.bilibili.com/x/space/wbi/arc/search"
BILIBILI_LEGACY_API = "https://api.bilibili.com/x/space/arc/search"
CACHE_PATH = SYSTEM / "automation" / "feed_cache.json"
DEFAULT_BILIBILI_CACHE_MINUTES = 15
DEFAULT_BILIBILI_STALE_DAYS = 7
DEFAULT_SOURCE_STALE_DAYS = 7
HTTP_TIMEOUT_SECONDS = 30
TRANSIENT_NETWORK_ERROR_MARKERS = (
    "nodename nor servname provided",
    "name or service not known",
    "temporary failure in name resolution",
    "network is unreachable",
    "connection timed out",
    "operation timed out",
    "timed out",
)
RELEVANT_TITLE_MARKERS = (
    "投资",
    "理财",
    "财富",
    "钱",
    "金融",
    "经济",
    "市场",
    "股市",
    "股票",
    "基金",
    "债券",
    "保险",
    "房产",
    "房地产",
    "上市",
    "融资",
    "并购",
    "资本",
    "估值",
    "财报",
    "利润",
    "行业",
    "产业",
    "供应链",
    "能源",
    "战争",
    "地缘",
    "制裁",
    "科技",
    "AI",
    "ai",
    "芯片",
    "半导体",
    "内存",
    "存储",
    "通胀",
    "利率",
    "汇率",
    "黄金",
    "白银",
    "美元",
    "人民币",
    "金融危机",
    "经济危机",
    "赚钱",
    "赚",
    "investment",
    "invest",
    "finance",
    "financial",
    "economy",
    "economics",
    "market",
    "markets",
    "stock",
    "stocks",
    "capital",
    "valuation",
    "earnings",
    "ipo",
    "etf",
    "bond",
    "bonds",
    "real estate",
)
WBI_MIXIN_KEY_TABLE = (
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35,
    27, 43, 5, 49, 33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13,
    37, 48, 7, 16, 24, 55, 40, 61, 26, 17, 0, 1, 60, 51, 30, 4,
    22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11, 36, 20, 34, 44, 52,
)


def today() -> str:
    return dt.date.today().isoformat()


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso_now() -> str:
    return now_utc().replace(microsecond=0).isoformat()


def slugify(value: str, fallback: str) -> str:
    value = re.sub(r"<[^>]+>", "", value)
    value = html.unescape(value).strip().lower()
    value = re.sub(r"https?://", "", value)
    value = re.sub(r"[^\w\u4e00-\u9fff]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value[:60] or fallback


def strip_html(value: str) -> str:
    value = re.sub(r"<br\s*/?>", "\n", value or "", flags=re.I)
    value = re.sub(r"</p\s*>", "\n", value, flags=re.I)
    value = re.sub(r"<[^>]+>", "", value)
    value = html.unescape(value)
    return re.sub(r"\n{3,}", "\n\n", value).strip()


def is_finance_relevant_title(title: str) -> bool:
    normalized = title.casefold()
    return any(marker.casefold() in normalized for marker in RELEVANT_TITLE_MARKERS)


def fetch_xml(url: str) -> ET.Element:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": browser_user_agent()},
    )
    with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
        data = response.read()
    return ET.fromstring(data)


def is_transient_network_error(exc: BaseException) -> bool:
    """Return True for DNS/connectivity failures that should defer intake."""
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


def text(node: ET.Element | None, default: str = "") -> str:
    if node is None or node.text is None:
        return default
    return node.text.strip()


def link_from_atom_entry(entry: ET.Element) -> str:
    for link in entry.findall(f"{ATOM}link"):
        if link.attrib.get("rel") == "alternate":
            return link.attrib.get("href", "")
    return ""


def parse_podcast(root: ET.Element, source: dict) -> list[dict]:
    channel = root.find("channel")
    if channel is None:
        return []
    items = []
    for item in channel.findall("item"):
        title = text(item.find("title"), "Untitled")
        published = text(item.find("pubDate"))
        link = text(item.find("link"))
        guid = text(item.find("guid"))
        duration = text(item.find(f"{ITUNES}duration"))
        description = strip_html(text(item.find("description")))
        items.append(
            {
                "source_type": "podcast",
                "title": title,
                "creator": source["display_name"],
                "url": link,
                "published": published,
                "id": guid,
                "duration": duration,
                "description": description,
            }
        )
    return items


def parse_youtube(root: ET.Element, source: dict) -> list[dict]:
    items = []
    for entry in root.findall(f"{ATOM}entry"):
        title = text(entry.find(f"{ATOM}title"), "Untitled")
        published = text(entry.find(f"{ATOM}published"))
        updated = text(entry.find(f"{ATOM}updated"))
        video_id = text(entry.find("{http://www.youtube.com/xml/schemas/2015}videoId"))
        group = entry.find(f"{MEDIA}group")
        description = ""
        if group is not None:
            description = strip_html(text(group.find(f"{MEDIA}description")))
        items.append(
            {
                "source_type": "youtube",
                "title": title,
                "creator": source["display_name"],
                "url": link_from_atom_entry(entry),
                "published": published,
                "updated": updated,
                "id": video_id,
                "duration": "",
                "description": description,
            }
        )
    return items


def bilibili_mid(source: dict) -> str:
    for key in ("channel_url", "feed_url"):
        value = source.get(key, "")
        match = re.search(r"space\.bilibili\.com/(\d+)", value)
        if match:
            return match.group(1)
    return ""


def browser_user_agent() -> str:
    return (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    )


def configured_bilibili_cookie() -> str:
    full_cookie = os.environ.get("BILIBILI_COOKIE", "").strip()
    if full_cookie:
        return full_cookie
    sessdata = os.environ.get("BILIBILI_SESSDATA", "").strip()
    if sessdata:
        return f"SESSDATA={sessdata}"
    return ""


def bilibili_headers(cookie: str = "") -> dict[str, str]:
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.bilibili.com/",
        "User-Agent": browser_user_agent(),
    }
    cookies = []
    configured_cookie = configured_bilibili_cookie()
    if configured_cookie:
        cookies.append(configured_cookie)
    if cookie:
        cookies.append(cookie)
    if cookies:
        headers["Cookie"] = "; ".join(cookies)
    return headers


def fetch_json(url: str, headers: dict[str, str]) -> dict:
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_SECONDS) as response:
        content_type = response.headers.get("Content-Type", "")
        body = response.read()
    if "json" not in content_type.lower() and body.lstrip().startswith(b"<"):
        raise ValueError("expected JSON but Bilibili returned an HTML risk-control page")
    return json.loads(body.decode("utf-8"))


def wbi_key(url: str) -> str:
    return Path(urllib.parse.urlparse(url).path).stem


def signed_wbi_params(params: dict[str, str | int], img_key: str, sub_key: str) -> str:
    source_key = img_key + sub_key
    mixin_key = "".join(source_key[index] for index in WBI_MIXIN_KEY_TABLE)[:32]
    signed = dict(params)
    signed["wts"] = int(time.time())
    cleaned = {
        key: re.sub(r"[!'()*]", "", str(value))
        for key, value in sorted(signed.items())
    }
    query = urllib.parse.urlencode(cleaned)
    cleaned["w_rid"] = hashlib.md5((query + mixin_key).encode("utf-8")).hexdigest()
    return urllib.parse.urlencode(cleaned)


def validate_bilibili_response(data: dict) -> dict:
    if data.get("code") not in (0, "0", None):
        raise ValueError(f"bilibili api returned code {data.get('code')}: {data.get('message', '')}")
    return data


def fetch_bilibili_wbi(mid: str, limit: int) -> dict:
    anonymous_headers = bilibili_headers()
    spi = fetch_json(BILIBILI_SPI_API, anonymous_headers)
    spi_data = spi.get("data", {})
    cookie = "; ".join(
        part
        for part in (
            f"buvid3={spi_data.get('b_3', '')}" if spi_data.get("b_3") else "",
            f"buvid4={spi_data.get('b_4', '')}" if spi_data.get("b_4") else "",
            f"b_nut={int(time.time())}",
        )
        if part
    )
    headers = bilibili_headers(cookie)
    nav = fetch_json(BILIBILI_NAV_API, headers)
    wbi_img = nav.get("data", {}).get("wbi_img", {})
    img_key = wbi_key(wbi_img.get("img_url", ""))
    sub_key = wbi_key(wbi_img.get("sub_url", ""))
    if not img_key or not sub_key:
        raise ValueError("Bilibili nav response did not include WBI keys")
    query = signed_wbi_params(
        {
            "mid": mid,
            "pn": 1,
            "ps": limit,
            "order": "pubdate",
            "platform": "web",
            "web_location": "333.999",
            "dm_img_list": "[]",
            "dm_img_str": "V2ViR0wgMS",
            "dm_cover_img_str": "QU5HTEUgKEludGVsLCBJbnRlbChSKSBJcmlzKFIpIFhlIEdyYXBoaWNz",
            "dm_img_inter": '{"ds":[],"wh":[0,0,0],"of":[0,0,0]}',
        },
        img_key,
        sub_key,
    )
    return validate_bilibili_response(fetch_json(f"{BILIBILI_WBI_API}?{query}", headers))


def fetch_bilibili_legacy(mid: str, limit: int) -> dict:
    query = urllib.parse.urlencode({"mid": mid, "pn": 1, "ps": limit, "order": "pubdate"})
    return validate_bilibili_response(
        fetch_json(f"{BILIBILI_LEGACY_API}?{query}", bilibili_headers())
    )


def fetch_bilibili_json(mid: str, limit: int) -> tuple[dict, str]:
    errors = []
    for method, fetcher in (("legacy", fetch_bilibili_legacy), ("wbi", fetch_bilibili_wbi)):
        try:
            return fetcher(mid, limit), method
        except Exception as exc:
            errors.append(f"fetch_bilibili_{method}: {exc}")
    raise RuntimeError("; ".join(errors))


def is_bilibili_rate_limited(exc: Exception) -> bool:
    message = str(exc).lower()
    return any(marker in message for marker in ("-799", "请求过于频繁", "rate limit", "risk-control"))


def parse_bilibili(data: dict, source: dict) -> list[dict]:
    payload = data.get("data", {})
    vlist = payload.get("list", {}).get("vlist", [])
    items = []
    for item in vlist:
        created = item.get("created")
        published = ""
        if isinstance(created, int):
            published = dt.datetime.fromtimestamp(created, tz=dt.timezone.utc).isoformat()
        arcurl = item.get("arcurl") or ""
        bvid = item.get("bvid") or item.get("aid") or ""
        url = arcurl or (f"https://www.bilibili.com/video/{bvid}" if bvid else "")
        description = item.get("description") or item.get("title") or ""
        items.append(
            {
                "source_type": "bilibili",
                "title": item.get("title", "Untitled"),
                "creator": source["display_name"],
                "url": url,
                "published": published,
                "updated": published,
                "id": bvid,
                "duration": item.get("length", ""),
                "description": description,
            }
        )
    return items


def cached_bilibili_items(source_cache: dict, source: dict) -> list[dict]:
    if source_cache.get("items"):
        return source_cache["items"]
    if source_cache.get("vlist"):
        return parse_bilibili(
            {"data": {"list": {"vlist": source_cache["vlist"]}}},
            source,
        )
    return []


def fetch_bilibili_items(source: dict, limit: int) -> tuple[list[dict], str]:
    mid = bilibili_mid(source)
    if not mid:
        raise ValueError("missing bilibili space mid")
    errors = []
    try:
        data, method = fetch_bilibili_json(mid, limit)
        return parse_bilibili(data, source), f"bilibili_{method}"
    except Exception as exc:
        errors.append(str(exc))

    fallback_url = source.get("fallback_feed_url", "").strip()
    if fallback_url:
        try:
            return parse_youtube(fetch_xml(fallback_url), source), "youtube_fallback"
        except Exception as exc:
            errors.append(f"fallback feed: {exc}")
    raise RuntimeError("; ".join(errors))


def note_path(item: dict, source: dict) -> Path:
    date = "undated"
    published = item.get("published") or ""
    iso_match = re.match(r"(\d{4}-\d{2}-\d{2})", published)
    if iso_match:
        date = iso_match.group(1)
    elif "," in published:
        try:
            parsed = dt.datetime.strptime(published, "%a, %d %b %Y %H:%M:%S %Z")
            date = parsed.date().isoformat()
        except ValueError:
            pass
    source_slug = slugify(source["display_name"], source["source_id"])
    title_slug = slugify(item["title"], item.get("id") or "item")
    return INBOX / f"{date}-{source_slug}-{title_slug}.md"


def frontmatter_value(value: str) -> str:
    escaped = value.replace('"', '\\"')
    return f'"{escaped}"'


def render_note(item: dict, source: dict) -> str:
    description = item.get("description") or "No RSS description provided."
    description = textwrap.indent(description, "> ")
    transcript_status = "not_checked"
    if item["source_type"] == "bilibili":
        transcript_status = "not_applicable"
    raw_completeness = "show_notes_only" if item.get("description") else "metadata_only"
    duration_line = f"- Duration: {item['duration']}\n" if item.get("duration") else ""
    updated_line = f"- Feed updated: {item['updated']}\n" if item.get("updated") else ""
    return f"""---
type: source-note
source_type: {item["source_type"]}
title: {frontmatter_value(item["title"])}
creator: {frontmatter_value(item["creator"])}
url: {item["url"]}
feed_url: {source["feed_url"]}
published: {item["published"]}
collected: {today()}
status: inbox
approved_source: true
consumed: false
reflected: false
ingested: false
transcript_status: {transcript_status}
raw_completeness: {raw_completeness}
tags: [{item["source_type"]}]
---

# {item["title"]}

## Metadata

- Source: [[source_registry#{source["display_name"]}]]
- Creator: {item["creator"]}
- URL: {item["url"]}
- Published: {item["published"]}
{updated_line}{duration_line}- Feed discovered: {today()}
- Feed item ID: {item.get("id", "")}

## RSS Notes

{description}

## Transcript / Raw Notes

Daily intake policy: check official transcripts/captions first; if unavailable for an approved source, run local Whisper transcription.

Current raw completeness: `{raw_completeness}`.

## Machine Summary

Not generated yet. Generate only after the user chooses this item for intake or asks for a pre-consumption preview.

## My Note

Write 3-5 sentences after consuming:

1. 
2. 
3. 

## Possible Wiki Links

- 
"""


def existing_inbox_urls() -> set[str]:
    urls: set[str] = set()
    for path in INBOX.glob("*.md"):
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for line in content.splitlines():
            if line.startswith("url: "):
                urls.add(line.removeprefix("url: ").strip().strip('"'))
                break
    return urls


def load_sources() -> list[dict]:
    return json.loads(CONFIG.read_text(encoding="utf-8"))["sources"]


def load_cache() -> dict:
    if not CACHE_PATH.exists():
        return {}
    return json.loads(CACHE_PATH.read_text(encoding="utf-8"))


def write_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def source_cache_keys(source: dict) -> list[str]:
    keys = [source.get("source_id", "")]
    for legacy in source.get("legacy_source_ids", []):
        if legacy and legacy not in keys:
            keys.append(legacy)
    return [key for key in keys if key]


def get_source_cache(cache: dict, source: dict) -> dict:
    for key in source_cache_keys(source):
        source_cache = cache.get(key)
        if source_cache:
            return source_cache
    return {}


def cached_items(source_cache: dict, source: dict) -> list[dict]:
    if source.get("type") == "bilibili":
        return cached_bilibili_items(source_cache, source)
    return source_cache.get("items", [])


def source_cache_window(source: dict, source_cache: dict) -> dt.timedelta:
    if source.get("type") == "bilibili":
        minutes = source_cache.get("cache_minutes", DEFAULT_BILIBILI_CACHE_MINUTES)
        return dt.timedelta(minutes=minutes)
    days = source_cache.get("cache_days", DEFAULT_SOURCE_STALE_DAYS)
    return dt.timedelta(days=days)


def source_cache_is_usable(source_cache: dict, source: dict, cached_at: dt.datetime | None) -> bool:
    cached = cached_items(source_cache, source)
    if not cached or cached_at is None:
        return False
    return True


def parse_iso(value: str) -> dt.datetime | None:
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=1, help="Items per source to create.")
    parser.add_argument("--dry-run", action="store_true", help="Print actions without writing notes.")
    parser.add_argument("--ignore-cache", action="store_true", help="Always check live sources before using stale fallback cache.")
    args = parser.parse_args()

    created = []
    skipped: list[str] = []
    failed: list[str] = []
    deferred: list[str] = []
    source_statuses: list[str] = []
    cache = load_cache()
    existing_urls = existing_inbox_urls()
    for source in load_sources():
        if not source.get("approved") or not source.get("auto_check_updates"):
            continue
        fetched_live = False
        try:
            if source["type"] == "bilibili":
                source_cache = get_source_cache(cache, source)
                cached_at = parse_iso(source_cache.get("last_success_at", ""))
                cache_window = source_cache_window(source, source_cache)
                cached_items_list = cached_items(source_cache, source)
                if not args.ignore_cache and cached_at and cached_items_list and now_utc() - cached_at < cache_window:
                    items = cached_items_list
                    cache_origin = source_cache.get("last_fetch_method", "unknown")
                    source_status = (
                        f"cache_fresh origin={cache_origin} "
                        f"cached_at={source_cache.get('last_success_at', 'unknown')}"
                    )
                else:
                    try:
                        items, fetch_method = fetch_bilibili_items(source, args.limit)
                        fetched_live = True
                        source_status = f"live_{fetch_method}"
                        if fetch_method == "youtube_fallback":
                            deferred.append(
                                f"{source['display_name']}: Bilibili unavailable; used approved YouTube fallback"
                            )
                    except Exception as exc:
                        if cached_items_list and cached_at is not None:
                            items = cached_items_list
                            cache_origin = source_cache.get("last_fetch_method", "unknown")
                            source_status = (
                                f"cache_stale origin={cache_origin} "
                                f"cached_at={source_cache.get('last_success_at', 'unknown')}"
                            )
                            deferred.append(
                                f"{source['display_name']}: network unavailable during live update check (using cached items from {source_cache.get('last_success_at', 'unknown')})"
                            )
                        elif is_transient_network_error(exc):
                            items = []
                            source_status = f"network_unavailable_{source['type']}"
                            deferred.append(
                                f"{source['display_name']}: network unavailable during live update check"
                            )
                        else:
                            failed.append(f"{source['display_name']}: {exc}")
                            continue
            else:
                source_cache = get_source_cache(cache, source)
                cached_at = parse_iso(source_cache.get("last_success_at", ""))
                cache_window = source_cache_window(source, source_cache)
                cached_items_list = cached_items(source_cache, source)
                try:
                    root = fetch_xml(source["feed_url"])
                    if source["type"] == "podcast":
                        items = parse_podcast(root, source)
                        source_status = "live_podcast"
                    elif source["type"] == "youtube":
                        items = parse_youtube(root, source)
                        source_status = "live_youtube"
                    else:
                        continue
                except Exception as exc:
                    if cached_items_list and cached_at is not None:
                        items = cached_items_list
                        cache_origin = source_cache.get("last_fetch_method", "unknown")
                        source_status = (
                            f"cache_stale origin={cache_origin} "
                            f"cached_at={source_cache.get('last_success_at', 'unknown')}"
                        )
                        deferred.append(
                            f"{source['display_name']}: network unavailable during live update check (using cached items from {source_cache.get('last_success_at', 'unknown')})"
                        )
                    elif not is_transient_network_error(exc):
                        raise
                    else:
                        items = []
                        source_status = f"network_unavailable_{source['type']}"
                        deferred.append(
                            f"{source['display_name']}: network unavailable during live update check"
                        )
        except Exception as exc:
            failed.append(f"{source['display_name']}: {exc}")
            continue
        source_statuses.append(f"{source['display_name']}: {source_status}")
        for item in items[: args.limit]:
            if source["type"] in {"podcast", "youtube"} and not is_finance_relevant_title(item["title"]):
                skipped.append(f"irrelevant title {item['title']}")
                continue
            path = note_path(item, source)
            if item.get("url") in existing_urls:
                skipped.append(f"existing url {item.get('url', '')}")
                continue
            if path.exists():
                skipped.append(f"existing file {path.relative_to(ROOT)}")
                continue
            if args.dry_run:
                created.append(path)
            else:
                path.write_text(render_note(item, source), encoding="utf-8")
                created.append(path)
                existing_urls.add(item.get("url", ""))
        if fetched_live and not args.dry_run:
            cache_entry = {
                "last_success_at": iso_now(),
                "last_fetch_method": f"live_{fetch_method}" if source["type"] == "bilibili" else f"live_{source['type']}",
                "items": items,
            }
            if source["type"] == "bilibili":
                cache_entry["cache_minutes"] = DEFAULT_BILIBILI_CACHE_MINUTES
            else:
                cache_entry["cache_days"] = DEFAULT_SOURCE_STALE_DAYS
            cache[source["source_id"]] = cache_entry

    if not args.dry_run:
        write_cache(cache)
    for path in created:
        print(f"create {path.relative_to(ROOT)}")
    for item in source_statuses:
        print(f"source {item}")
    for item in skipped:
        print(f"skip {item}")
    for item in deferred:
        print(f"defer {item}")
    for item in failed:
        print(f"fail {item}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
