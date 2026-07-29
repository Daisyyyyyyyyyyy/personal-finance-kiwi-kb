#!/usr/bin/env python3
"""Knowledge base health check.

The health check is read-mostly. It writes a dated report under `_system/health/`
and appends a short log entry when `--write` is passed.

It never marks user material as consumed/reflected and never approves new
sources.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SYSTEM = ROOT / "_system"
WIKI = ROOT / "wiki"
HEALTH_DIR = SYSTEM / "health"
INBOX = SYSTEM / "inbox"
RAW = SYSTEM / "raw"
TOPICS = WIKI / "topics"
SOURCES = SYSTEM / "source_cards"
DASHBOARD = ROOT / "dashboard"
TEMPLATES = SYSTEM / "templates"
ROOT_READER_ENTRIES = {"00_Home.md", "wiki", "profile", "dashboard", "_system"}
ROOT_TECHNICAL_EXCEPTIONS = {
    "AGENTS.md",
    "LICENSE",
    "README.md",
    "automation",
}
WIKI_ROOT_ENTRIES = {"notes", "topics"}


def today() -> str:
    return dt.date.today().isoformat()


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def markdown_files() -> list[Path]:
    ignored_parts = {".obsidian", ".git", "__pycache__"}
    files = []
    for path in ROOT.rglob("*.md"):
        if ignored_parts.intersection(path.parts):
            continue
        if HEALTH_DIR in path.parents or TEMPLATES in path.parents:
            continue
        files.append(path)
    return sorted(files)


def frontmatter_value(content: str, key: str) -> str:
    match = re.search(rf"^{re.escape(key)}:\s*(.*)$", content, flags=re.M)
    if not match:
        return ""
    return match.group(1).strip().strip('"')


def wikilinks(content: str) -> list[str]:
    links = []
    for match in re.findall(r"\[\[([^\]|#]+)", content):
        link = match.strip()
        if link:
            links.append(link)
    return links


def all_note_stems(files: list[Path]) -> set[str]:
    return {path.stem for path in files}


def check_broken_links(files: list[Path]) -> list[tuple[str, str]]:
    stems = all_note_stems(files)
    broken = []
    for path in files:
        content = read(path)
        for link in wikilinks(content):
            if link not in stems:
                broken.append((str(path.relative_to(ROOT)), link))
    return broken


def check_orphan_topics(files: list[Path]) -> list[str]:
    inbound = Counter()
    for path in files:
        if TOPICS in path.parents:
            continue
        for link in wikilinks(read(path)):
            inbound[link] += 1
    orphans = []
    for path in sorted(TOPICS.glob("*.md")):
        if inbound[path.stem] == 0 and path.stem != "index":
            orphans.append(str(path.relative_to(ROOT)))
    return orphans


def check_raw_books_without_source_cards() -> list[str]:
    missing = []
    source_cards = {path.stem for path in SOURCES.glob("*.md")}
    for book_dir in sorted((RAW / "books").glob("*")):
        if not book_dir.is_dir():
            continue
        expected = f"{book_dir.name}.source-card"
        if expected not in source_cards:
            missing.append(str(book_dir.relative_to(ROOT)))
    return missing


def check_source_cards_without_raw_refs() -> list[str]:
    missing = []
    for path in sorted(SOURCES.glob("*.md")):
        content = read(path)
        raw_refs = re.findall(r"(?:_system/)?raw/[^\s`)]+", content)
        if not raw_refs:
            continue
        for ref in raw_refs:
            clean_ref = ref.rstrip(".,")
            ref_path = ROOT / clean_ref
            if clean_ref.startswith("raw/"):
                ref_path = SYSTEM / clean_ref
            if not ref_path.exists():
                missing.append(f"{path.relative_to(ROOT)} -> {ref}")
    return missing


def parse_date(value: str) -> dt.date | None:
    match = re.search(r"(\d{4}-\d{2}-\d{2})", value or "")
    if not match:
        return None
    try:
        return dt.date.fromisoformat(match.group(1))
    except ValueError:
        return None


def check_stale_inbox(days: int) -> list[str]:
    stale = []
    cutoff = dt.date.today() - dt.timedelta(days=days)
    for path in sorted(INBOX.glob("*.md")):
        content = read(path)
        status = frontmatter_value(content, "status")
        if status not in {"inbox", "queued"}:
            continue
        collected = parse_date(frontmatter_value(content, "collected"))
        if collected and collected < cutoff:
            stale.append(f"{path.relative_to(ROOT)} collected={collected} status={status}")
    return stale


def check_unreflected_consumed(files: list[Path]) -> list[str]:
    items = []
    for path in files:
        content = read(path)
        consumed = frontmatter_value(content, "consumed")
        reflected = frontmatter_value(content, "reflected")
        if consumed == "true" and reflected != "true":
            items.append(str(path.relative_to(ROOT)))
    return items


def check_dashboard_open_assumptions() -> list[str]:
    open_items = []
    labels = [
        "Expected annual return",
        "Expected nominal annual return",
        "Inflation assumption",
        "Expected inflation",
        "预期年回报率",
        "预期名义年回报率",
        "通胀率假设",
        "预期通胀率",
    ]
    for path in sorted(DASHBOARD.glob("*.md")):
        content = read(path)
        for label in labels:
            if re.search(rf"\|\s*{re.escape(label)}\s*\|\s*(to choose|待确定|)\s*\|", content):
                open_items.append(f"{path.relative_to(ROOT)} -> {label}")
    return open_items


def check_claims_without_sources() -> list[str]:
    weak = []
    for path in sorted(TOPICS.glob("*.md")):
        content = read(path)
        if "sources:\n  - " not in content and "status: stub" not in content:
            weak.append(str(path.relative_to(ROOT)))
    return weak


def check_frontstage_layout() -> list[str]:
    findings = []
    allowed_root = ROOT_READER_ENTRIES | ROOT_TECHNICAL_EXCEPTIONS
    for path in sorted(ROOT.iterdir()):
        if path.name.startswith(".") or path.name in allowed_root:
            continue
        findings.append(f"unexpected root entry: {path.name}")

    for path in sorted(WIKI.iterdir()):
        if path.name not in WIKI_ROOT_ENTRIES:
            findings.append(f"non-knowledge item in wiki root: {path.relative_to(ROOT)}")

    for name in ROOT_READER_ENTRIES - {"00_Home.md"}:
        path = ROOT / name
        if path.is_dir() and not any(path.iterdir()):
            findings.append(f"empty reader-facing root folder: {name}")
    return findings


def render_section(title: str, items: list[str] | list[tuple[str, str]]) -> str:
    lines = [f"## {title}", ""]
    if not items:
        lines.append("- OK")
        return "\n".join(lines)
    for item in items:
        if isinstance(item, tuple):
            lines.append(f"- `{item[0]}` -> `[[{item[1]}]]`")
        else:
            lines.append(f"- `{item}`")
    return "\n".join(lines)


def build_report(stale_days: int) -> tuple[str, dict[str, int]]:
    files = markdown_files()
    checks = {
        "frontstage_layout": check_frontstage_layout(),
        "broken_links": check_broken_links(files),
        "orphan_topics": check_orphan_topics(files),
        "raw_books_without_source_cards": check_raw_books_without_source_cards(),
        "source_cards_with_missing_raw_refs": check_source_cards_without_raw_refs(),
        "stale_inbox": check_stale_inbox(stale_days),
        "unreflected_consumed": check_unreflected_consumed(files),
        "dashboard_open_assumptions": check_dashboard_open_assumptions(),
        "topic_pages_without_sources": check_claims_without_sources(),
    }
    counts = {name: len(items) for name, items in checks.items()}
    total = sum(counts.values())
    lines = [
        "---",
        "type: health-check",
        f"title: Knowledge Base Health Check {today()}",
        f"created: {today()}",
        "status: generated",
        "---",
        "",
        f"# Knowledge Base Health Check {today()}",
        "",
        "This report is generated automatically. It does not mark human learning as consumed or reflected.",
        "",
        "## Summary",
        "",
        f"- Total findings: {total}",
        f"- Frontstage layout: {counts['frontstage_layout']}",
        f"- Broken links: {counts['broken_links']}",
        f"- Orphan topics: {counts['orphan_topics']}",
        f"- Stale inbox items: {counts['stale_inbox']}",
        f"- Open dashboard assumptions: {counts['dashboard_open_assumptions']}",
        "",
        render_section("Frontstage Layout", checks["frontstage_layout"]),
        "",
        render_section("Broken Wikilinks", checks["broken_links"]),
        "",
        render_section("Orphan Topics", checks["orphan_topics"]),
        "",
        render_section("Raw Books Without Source Cards", checks["raw_books_without_source_cards"]),
        "",
        render_section("Source Cards With Missing Raw References", checks["source_cards_with_missing_raw_refs"]),
        "",
        render_section(f"Stale Inbox Items Older Than {stale_days} Days", checks["stale_inbox"]),
        "",
        render_section("Consumed But Not Reflected", checks["unreflected_consumed"]),
        "",
        render_section("Dashboard Open Assumptions", checks["dashboard_open_assumptions"]),
        "",
        render_section("Topic Pages Without Sources", checks["topic_pages_without_sources"]),
        "",
        "## Suggested Follow-Up",
        "",
        "- Fix broken wikilinks before adding new topic pages.",
        "- Push stale inbox items either to `queued`, `archived`, or a reflection checkpoint.",
        "- Review dashboard assumptions during monthly review.",
    ]
    return "\n".join(lines) + "\n", counts


def append_log(report_path: Path, counts: dict[str, int]) -> None:
    log = SYSTEM / "logs" / "log.md"
    lines = [
        "",
        f"## [{today()}] automation | Knowledge base health check",
        "",
        f"- Generated `{report_path.relative_to(ROOT)}`.",
        f"- Total findings: {sum(counts.values())}.",
        f"- Frontstage layout: {counts.get('frontstage_layout', 0)}.",
        f"- Broken links: {counts.get('broken_links', 0)}; stale inbox: {counts.get('stale_inbox', 0)}; open dashboard assumptions: {counts.get('dashboard_open_assumptions', 0)}.",
    ]
    log.write_text(log.read_text(encoding="utf-8").rstrip() + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--stale-days", type=int, default=7)
    args = parser.parse_args()

    report, counts = build_report(args.stale_days)
    if args.write:
        HEALTH_DIR.mkdir(parents=True, exist_ok=True)
        report_path = HEALTH_DIR / f"{today()}-health-check.md"
        report_path.write_text(report, encoding="utf-8")
        append_log(report_path, counts)
        print(f"wrote {report_path.relative_to(ROOT)}")
    else:
        print(report)
        print("dry run only; pass --write to save report")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
