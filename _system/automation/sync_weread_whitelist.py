#!/usr/bin/env python3
"""Align the Weread plugin whitelist with user-approved books."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from daily_intake import ROOT, WEREAD_INBOX, approved_book_titles, is_approved_book


PLUGIN_DATA = ROOT / ".obsidian" / "plugins" / "obsidian-weread-plugin" / "data.json"


def frontmatter_value(content: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}:\s*(.*)$", content, flags=re.M)
    if not match:
        return ""
    return match.group(1).strip().strip('"')


def approved_weread_books() -> tuple[list[dict[str, str]], list[str]]:
    approved_titles = approved_book_titles()
    matches: dict[str, dict[str, str]] = {}
    matched_approved: set[str] = set()
    for path in sorted(WEREAD_INBOX.glob("*.md")):
        content = path.read_text(encoding="utf-8", errors="replace")
        book_id = frontmatter_value(content, "bookId")
        title = frontmatter_value(content, "title") or path.stem
        if not book_id or not is_approved_book(title, approved_titles):
            continue
        matches[book_id] = {"book_id": book_id, "title": title, "path": str(path.relative_to(ROOT))}
        for approved in approved_titles:
            if is_approved_book(title, [approved]):
                matched_approved.add(approved)
    missing = [title for title in approved_titles if title not in matched_approved]
    return sorted(matches.values(), key=lambda item: item["title"]), missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update the Weread plugin configuration.")
    args = parser.parse_args()

    if not PLUGIN_DATA.exists():
        raise SystemExit("Weread plugin data.json was not found.")

    matches, missing = approved_weread_books()
    print("Approved WeRead matches:")
    for item in matches:
        print(f"- {item['title']} ({item['book_id']})")
    if missing:
        print("Approved books not found in the local WeRead catalog:")
        for title in missing:
            print(f"- {title}")

    if not args.write:
        print("Dry run only; pass --write to update the plugin whitelist.")
        return 0

    data = json.loads(PLUGIN_DATA.read_text(encoding="utf-8"))
    data["noteLocation"] = "_system/inbox/weread"
    data["syncMode"] = "whitelist"
    data["notesWhitelist"] = ",".join(item["book_id"] for item in matches)
    PLUGIN_DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Updated Weread whitelist with {len(matches)} approved book(s).")
    if missing:
        print("Use the Weread book selector after confirming a missing title is on the shelf.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
