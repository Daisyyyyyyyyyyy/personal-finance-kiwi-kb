#!/usr/bin/env python3
"""Packaging regression tests for fresh-vault setup."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock


MODULE_PATH = Path(__file__).with_name("init_personal_finance_kb.py")
SPEC = importlib.util.spec_from_file_location("init_personal_finance_kb", MODULE_PATH)
assert SPEC and SPEC.loader
setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup)


class InitPersonalFinanceKbTests(unittest.TestCase):
    @mock.patch.object(setup, "ask_yes_no", side_effect=[True, False])
    @mock.patch.object(
        setup,
        "ask",
        side_effect=[
            "Creator",
            "https://space.bilibili.com/123456",
            "https://www.youtube.com/feeds/videos.xml?channel_id=abc",
        ],
    )
    def test_collect_bilibili_source(self, _ask, _ask_yes_no) -> None:
        source = setup.normalize_source(
            setup.collect_bilibili_sources()[0],
            0,
            "local_whisper",
        )
        self.assertEqual(source["type"], "bilibili")
        self.assertEqual(source["auto_fetch_transcript"], "never")
        self.assertIn("youtube.com/feeds/videos.xml", source["fallback_feed_url"])

    def test_copy_support_files_includes_daily_runner(self) -> None:
        repo_root = MODULE_PATH.parents[3]
        with tempfile.TemporaryDirectory() as temp_dir:
            vault = Path(temp_dir)
            setup.copy_support_files(repo_root, vault, force=True)
            automation = vault / "_system" / "automation"
            self.assertTrue((automation / "daily_intake.py").exists())
            self.assertTrue((automation / "check_feeds.py").exists())
            self.assertTrue((automation / "install_media_tools.py").exists())
            self.assertTrue((automation / "install_whisper_model.py").exists())
            self.assertTrue((automation / "doctor.py").exists())
            self.assertFalse((automation / "test_check_feeds.py").exists())
            self.assertTrue((vault / "automation" / "daily_intake.py").exists())
            self.assertTrue((vault / ".codex" / "rules" / "personal-finance-kb.rules").exists())


if __name__ == "__main__":
    unittest.main()
