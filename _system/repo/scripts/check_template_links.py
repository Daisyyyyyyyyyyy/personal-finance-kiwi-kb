#!/usr/bin/env python3
"""Check Obsidian wikilinks inside the public vault template."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)")


def build_index(root: Path) -> set[str]:
    return {path.stem for path in root.rglob("*.md")}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vault", default="_system/repo/vault-template", help="Vault/template path to check.")
    args = parser.parse_args()

    root = Path(args.vault)
    names = build_index(root)
    broken: list[tuple[str, str]] = []
    for path in sorted(root.rglob("*.md")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for link in WIKILINK_RE.findall(text):
            if link not in names:
                broken.append((str(path), link))

    if broken:
        print(f"Broken wikilinks: {len(broken)}")
        for path, link in broken:
            print(f"- {path}: [[{link}]]")
        return 1
    print("Broken wikilinks: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
