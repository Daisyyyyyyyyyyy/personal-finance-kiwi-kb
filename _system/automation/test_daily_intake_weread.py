#!/usr/bin/env python3

import unittest
import sys
import tempfile
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daily_intake
from daily_intake import is_approved_book, matched_approved_book_title


class WeReadApprovalTests(unittest.TestCase):
    def test_matches_approved_title_with_subtitle(self) -> None:
        approved = ["穷查理宝典", "财富捷径"]
        title = "穷查理宝典：查理·芒格智慧箴言录（全新增订本）"
        self.assertEqual(matched_approved_book_title(title, approved), "穷查理宝典")

    def test_rejects_unapproved_shelf_book(self) -> None:
        self.assertFalse(is_approved_book("金钱心理学（全新增订版）", ["穷查理宝典", "财富捷径"]))

    @mock.patch.object(daily_intake.sys, "platform", "darwin")
    @mock.patch.dict(
        daily_intake.os.environ,
        {"CODEX_SANDBOX_NETWORK_DISABLED": "1"},
        clear=True,
    )
    @mock.patch.object(daily_intake.ctypes, "CDLL")
    def test_detects_macos_codex_network_sandbox(self, cdll) -> None:
        cdll.return_value.sandbox_check.return_value = 1
        self.assertTrue(daily_intake.codex_sandbox_blocks_network())

    @mock.patch.object(daily_intake.sys, "platform", "darwin")
    @mock.patch.dict(
        daily_intake.os.environ,
        {"CODEX_SANDBOX_NETWORK_DISABLED": "1"},
        clear=True,
    )
    @mock.patch.object(daily_intake.ctypes, "CDLL")
    def test_allows_escalated_process_with_stale_environment_flag(self, cdll) -> None:
        cdll.return_value.sandbox_check.return_value = 0
        self.assertFalse(daily_intake.codex_sandbox_blocks_network())

    def test_growth_candidates_require_terminal_transcript_and_uningested(self) -> None:
        sources = [
            {
                "source_id": "demo-podcast",
                "display_name": "Demo Podcast",
                "feed_url": "https://example.com/feed.xml",
                "auto_fetch_transcript": "always",
            }
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = Path(temp_dir)
            (inbox / "2026-07-29-ready.md").write_text(
                """---
source_type: podcast
title: Ready
creator: Demo Podcast
feed_url: https://example.com/feed.xml
published: 2026-07-29T00:00:00Z
consumed: false
reflected: false
ingested: false
transcript_status: machine_transcript
---
""",
                encoding="utf-8",
            )
            (inbox / "2026-07-28-pending.md").write_text(
                """---
source_type: podcast
title: Pending
creator: Demo Podcast
feed_url: https://example.com/feed.xml
published: 2026-07-28T00:00:00Z
ingested: false
transcript_status: needs_transcription
---
""",
                encoding="utf-8",
            )
            (inbox / "2026-07-27-ingested.md").write_text(
                """---
source_type: podcast
title: Ingested
creator: Demo Podcast
feed_url: https://example.com/feed.xml
published: 2026-07-27T00:00:00Z
ingested: true
transcript_status: official_transcript
---
""",
                encoding="utf-8",
            )
            with (
                mock.patch.object(daily_intake, "INBOX", inbox),
                mock.patch.object(daily_intake, "ROOT", inbox.parent),
            ):
                candidates = daily_intake.knowledge_growth_candidates(sources, 2)

        self.assertEqual([item["title"] for item in candidates], ["Ready"])
        self.assertEqual(candidates[0]["consumed"], "false")
        self.assertEqual(candidates[0]["reflected"], "false")
        self.assertEqual(candidates[0]["ingested"], "false")
        self.assertEqual(candidates[0]["completion_status"], "kiwi_ready")
        self.assertEqual(candidates[0]["completion_learning_status"], "ai_draft")

    def test_growth_candidate_preserves_existing_human_status(self) -> None:
        sources = [
            {
                "source_id": "demo-podcast",
                "display_name": "Demo Podcast",
                "feed_url": "https://example.com/feed.xml",
                "auto_fetch_transcript": "always",
            }
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = Path(temp_dir)
            (inbox / "2026-07-29-consumed.md").write_text(
                """---
source_type: podcast
title: Consumed
creator: Demo Podcast
feed_url: https://example.com/feed.xml
published: 2026-07-29T00:00:00Z
consumed: true
reflected: false
ingested: false
transcript_status: machine_transcript
---
""",
                encoding="utf-8",
            )
            with (
                mock.patch.object(daily_intake, "INBOX", inbox),
                mock.patch.object(daily_intake, "ROOT", inbox.parent),
            ):
                candidate = daily_intake.knowledge_growth_candidates(sources, 1)[0]

        self.assertEqual(candidate["completion_status"], "consumed")
        self.assertEqual(candidate["completion_learning_status"], "human_consumed")

    def test_growth_candidates_respect_limit_and_newest_first(self) -> None:
        sources = [
            {
                "source_id": "demo-youtube",
                "display_name": "Demo Channel",
                "feed_url": "https://example.com/youtube.xml",
                "auto_fetch_transcript": "always",
            }
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            inbox = Path(temp_dir)
            for day in (27, 28, 29):
                (inbox / f"2026-07-{day}-video.md").write_text(
                    f"""---
source_type: youtube
title: Video {day}
creator: Demo Channel
feed_url: https://example.com/youtube.xml
published: 2026-07-{day}T00:00:00Z
ingested: false
transcript_status: official_caption
---
""",
                    encoding="utf-8",
                )
            with (
                mock.patch.object(daily_intake, "INBOX", inbox),
                mock.patch.object(daily_intake, "ROOT", inbox.parent),
            ):
                candidates = daily_intake.knowledge_growth_candidates(sources, 2)

        self.assertEqual([item["title"] for item in candidates], ["Video 29", "Video 28"])


if __name__ == "__main__":
    unittest.main()
