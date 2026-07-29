#!/usr/bin/env python3
"""End-to-end tests for immutable-template vault bootstrap."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS.parents[2]
BOOTSTRAP = SCRIPTS / "bootstrap_personal_finance_kb.py"
TEMPLATE = REPO_ROOT / "_system" / "repo" / "vault-template"


def tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        digest.update(str(path.relative_to(root)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def metadata_only_config() -> dict:
    return {
        "prerequisites": {
            "chatgpt_desktop_confirmed": True,
            "obsidian_confirmed": True,
        },
        "language": "zh-CN",
        "cadence_hours": 24,
        "transcript_policy": {
            "mode": "metadata_only",
            "local_model": "ggml-small.bin",
        },
        "sources": [
            {
                "type": "podcast",
                "display_name": "Demo Podcast",
                "feed_url": "https://example.com/feed.xml",
            }
        ],
        "books": [],
        "install": {
            "media_tools": False,
            "whisper_model": False,
            "whisper_cpp": False,
        },
    }


class BootstrapTests(unittest.TestCase):
    def test_fresh_bootstrap_keeps_template_immutable_and_passes_doctor(self) -> None:
        before = tree_digest(TEMPLATE)
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            config = temp / "setup.json"
            vault = temp / "vault"
            config.write_text(
                json.dumps(metadata_only_config(), ensure_ascii=False),
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            result = subprocess.run(
                [
                    sys.executable,
                    str(BOOTSTRAP),
                    "--vault",
                    str(vault),
                    "--config",
                    str(config),
                    "--non-interactive",
                    "--skip-dependencies",
                ],
                cwd=REPO_ROOT,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("Demo Podcast", (vault / "_system/raw/source_registry.md").read_text())
            self.assertTrue((vault / "_system/automation/bootstrap_receipt.json").exists())
            self.assertTrue((vault / ".gitignore").exists())
            doctor = subprocess.run(
                [
                    sys.executable,
                    str(vault / "_system/automation/doctor.py"),
                    "--vault",
                    str(vault),
                ],
                cwd=vault,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            self.assertEqual(doctor.returncode, 0, doctor.stdout)
            self.assertIn('"status": "ready"', doctor.stdout)
            require_automation = subprocess.run(
                [
                    sys.executable,
                    str(vault / "_system/automation/doctor.py"),
                    "--vault",
                    str(vault),
                    "--require-automation",
                ],
                cwd=vault,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            self.assertNotEqual(require_automation.returncode, 0)
            self.assertIn("daily automation receipt missing", require_automation.stdout)
            automation_receipt = vault / "_system/automation/automation_receipt.json"
            automation_receipt.write_text(
                json.dumps(
                    {
                        "status": "ACTIVE",
                        "runner": "python3 automation/daily_intake.py",
                        "managed_by": "codex_automation",
                        "consumed_reflected_unchanged": True,
                    }
                ),
                encoding="utf-8",
            )
            ready = subprocess.run(
                [
                    sys.executable,
                    str(vault / "_system/automation/doctor.py"),
                    "--vault",
                    str(vault),
                    "--require-automation",
                ],
                cwd=vault,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            self.assertEqual(ready.returncode, 0, ready.stdout)
            self.assertIn('"status": "ready"', ready.stdout)
        self.assertEqual(tree_digest(TEMPLATE), before)

    def test_bootstrap_rejects_target_inside_public_repo(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            config = Path(temp_dir) / "setup.json"
            config.write_text(json.dumps(metadata_only_config()), encoding="utf-8")
            target = REPO_ROOT / "_unsafe_test_vault"
            result = subprocess.run(
                [
                    sys.executable,
                    str(BOOTSTRAP),
                    "--vault",
                    str(target),
                    "--config",
                    str(config),
                    "--non-interactive",
                    "--skip-dependencies",
                ],
                cwd=REPO_ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("outside the cloned public repository", result.stdout)
            self.assertFalse(target.exists())

    def test_noninteractive_bootstrap_requires_app_confirmations(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            config_data = metadata_only_config()
            config_data["prerequisites"]["obsidian_confirmed"] = False
            config = temp / "setup.json"
            config.write_text(json.dumps(config_data), encoding="utf-8")
            vault = temp / "vault"
            result = subprocess.run(
                [
                    sys.executable,
                    str(BOOTSTRAP),
                    "--vault",
                    str(vault),
                    "--config",
                    str(config),
                    "--non-interactive",
                    "--skip-dependencies",
                ],
                cwd=REPO_ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Install Obsidian first", result.stdout)
            self.assertFalse(vault.exists())


if __name__ == "__main__":
    unittest.main()
