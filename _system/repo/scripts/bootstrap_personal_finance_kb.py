#!/usr/bin/env python3
"""Create and configure a private vault from the immutable public template."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

import init_personal_finance_kb as setup


REPO_ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = REPO_ROOT / "_system" / "repo" / "vault-template"
DEFAULT_VAULT = Path.home() / "Documents" / "Personal Finance Knowledge Base"
BOOTSTRAP_RECEIPT = Path("_system/automation/bootstrap_receipt.json")
CHATGPT_DOWNLOAD = "https://chatgpt.com/download/"
OBSIDIAN_DOWNLOAD = "https://obsidian.md/download"


def inside_repo(path: Path) -> bool:
    path = path.resolve()
    return path == REPO_ROOT or REPO_ROOT in path.parents


def validate_prerequisites(config: dict) -> None:
    prerequisites = config.get("prerequisites", {})
    if not prerequisites.get("chatgpt_desktop_confirmed"):
        raise ValueError(
            "Install the ChatGPT desktop app with Codex access first: "
            f"{CHATGPT_DOWNLOAD}"
        )
    if not prerequisites.get("obsidian_confirmed"):
        raise ValueError(f"Install Obsidian first: {OBSIDIAN_DOWNLOAD}")


def confirm_prerequisites() -> dict:
    print("\nRequired desktop apps")
    print(f"- ChatGPT desktop with Codex: {CHATGPT_DOWNLOAD}")
    print(f"- Obsidian: {OBSIDIAN_DOWNLOAD}")
    chatgpt_ready = setup.ask_yes_no("Have you installed and signed in to ChatGPT desktop?", False)
    obsidian_ready = setup.ask_yes_no("Have you installed Obsidian?", False)
    if not chatgpt_ready or not obsidian_ready:
        raise ValueError("Install both required apps, then run bootstrap again.")
    return {
        "chatgpt_desktop_confirmed": True,
        "obsidian_confirmed": True,
    }


def bootstrap(
    vault: Path,
    config: dict,
    *,
    force_config: bool = False,
    skip_dependencies: bool = False,
) -> dict:
    vault = vault.expanduser().resolve()
    validate_prerequisites(config)
    if inside_repo(vault):
        raise ValueError(
            "Target vault must be outside the cloned public repository; "
            "the bundled vault-template is immutable."
        )
    receipt_path = vault / BOOTSTRAP_RECEIPT
    if vault.exists() and any(vault.iterdir()) and not receipt_path.exists():
        raise ValueError(f"Target exists and is not an initialized Personal Finance KB: {vault}")
    created = not vault.exists() or not any(vault.iterdir())
    if created:
        vault.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(TEMPLATE, vault, dirs_exist_ok=True)
    summary = setup.apply_setup(
        REPO_ROOT,
        vault,
        config,
        force=created or force_config,
        skip_dependencies=skip_dependencies,
    )
    receipt = {
        "status": "configured",
        "created_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "repository": "Daisyyyyyyyyyyy/personal-finance-kiwi-kb",
        "vault": str(vault),
        "template_mutated": False,
        "automation": "pending",
    }
    setup.write_json(receipt_path, receipt)
    return {**summary, "created": created, "bootstrap_receipt": str(receipt_path)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vault", type=Path, default=DEFAULT_VAULT)
    parser.add_argument("--config", type=Path, help="JSON config prepared by Codex or the user.")
    parser.add_argument("--non-interactive", action="store_true")
    parser.add_argument("--force-config", action="store_true")
    parser.add_argument("--skip-dependencies", action="store_true")
    args = parser.parse_args()

    if args.config:
        config = json.loads(args.config.expanduser().read_text(encoding="utf-8"))
    elif args.non_interactive:
        raise SystemExit("--non-interactive requires --config")
    else:
        print("\nPersonal Finance Kiwi KB bootstrap\n")
        prerequisites = confirm_prerequisites()
        config = setup.collect_interactive_config()
        config["prerequisites"] = prerequisites
    try:
        summary = bootstrap(
            args.vault,
            config,
            force_config=args.force_config,
            skip_dependencies=args.skip_dependencies,
        )
    except ValueError as error:
        raise SystemExit(str(error)) from error
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("\nVault configured. Create the daily automation, then run:")
    print(f"python3 {summary['vault']}/_system/automation/doctor.py --vault {summary['vault']} --require-automation")
    return 0


if __name__ == "__main__":
    sys.exit(main())
