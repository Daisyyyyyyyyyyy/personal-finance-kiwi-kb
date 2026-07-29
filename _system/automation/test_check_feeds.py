#!/usr/bin/env python3
"""Regression tests for feed parsing and Bilibili fallback behavior."""

from __future__ import annotations

import contextlib
import io
import importlib.util
import socket
import unittest
import urllib.error
import urllib.parse
from pathlib import Path
from unittest import mock


MODULE_PATH = Path(__file__).with_name("check_feeds.py")
SPEC = importlib.util.spec_from_file_location("check_feeds", MODULE_PATH)
assert SPEC and SPEC.loader
check_feeds = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_feeds)


class CheckFeedsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.source = {
            "source_id": "creator",
            "display_name": "Creator",
            "feed_url": "https://space.bilibili.com/123",
            "channel_url": "https://space.bilibili.com/123",
            "fallback_feed_url": "https://www.youtube.com/feed.xml",
        }

    def test_bilibili_mid(self) -> None:
        self.assertEqual(check_feeds.bilibili_mid(self.source), "123")

    def test_parse_bilibili(self) -> None:
        data = {
            "data": {
                "list": {
                    "vlist": [
                        {
                            "title": "Video",
                            "bvid": "BV123",
                            "created": 1_700_000_000,
                            "length": "10:00",
                        }
                    ]
                }
            }
        }
        item = check_feeds.parse_bilibili(data, self.source)[0]
        self.assertEqual(item["url"], "https://www.bilibili.com/video/BV123")
        self.assertEqual(item["source_type"], "bilibili")

    def test_finance_relevant_title(self) -> None:
        self.assertTrue(check_feeds.is_finance_relevant_title("SpaceX上市，背后在玩什么资本游戏?"))
        self.assertTrue(check_feeds.is_finance_relevant_title("伊朗战争，和全球能源格局"))
        self.assertTrue(check_feeds.is_finance_relevant_title("内存暴涨，谁在哭？谁在笑？"))
        self.assertFalse(check_feeds.is_finance_relevant_title("做自媒体6年了，我想说"))
        self.assertFalse(check_feeds.is_finance_relevant_title("来南极旅游是种什么体验?"))

    @mock.patch.object(check_feeds, "fetch_xml")
    @mock.patch.object(check_feeds, "fetch_bilibili_json")
    def test_youtube_fallback_after_bilibili_failure(self, fetch_bilibili, fetch_xml) -> None:
        fetch_bilibili.side_effect = RuntimeError("risk control")
        fetch_xml.return_value = check_feeds.ET.fromstring(
            """<feed xmlns="http://www.w3.org/2005/Atom"
                xmlns:yt="http://www.youtube.com/xml/schemas/2015">
                <entry><yt:videoId>abc</yt:videoId><title>Fallback</title>
                <published>2026-07-13T00:00:00+00:00</published>
                <link rel="alternate" href="https://youtu.be/abc" /></entry>
                </feed>"""
        )
        items, method = check_feeds.fetch_bilibili_items(self.source, 3)
        self.assertEqual(method, "youtube_fallback")
        self.assertEqual(items[0]["id"], "abc")

    @mock.patch.object(check_feeds, "fetch_bilibili_json")
    def test_live_bilibili_method_is_explicit(self, fetch_bilibili) -> None:
        fetch_bilibili.return_value = (
            {"code": 0, "data": {"list": {"vlist": []}}},
            "legacy",
        )
        _items, method = check_feeds.fetch_bilibili_items(self.source, 3)
        self.assertEqual(method, "bilibili_legacy")

    def test_cached_items_support_current_format(self) -> None:
        cached = [{"title": "Cached", "url": "https://example.com"}]
        self.assertEqual(
            check_feeds.cached_bilibili_items({"items": cached}, self.source),
            cached,
        )

    def test_bilibili_json_uses_legacy_before_wbi(self) -> None:
        calls = []

        def legacy(_mid, _limit):
            calls.append("legacy")
            return {"code": 0, "data": {"list": {"vlist": []}}}

        def wbi(_mid, _limit):
            calls.append("wbi")
            return {"code": 0, "data": {"list": {"vlist": []}}}

        with mock.patch.object(check_feeds, "fetch_bilibili_legacy", side_effect=legacy):
            with mock.patch.object(check_feeds, "fetch_bilibili_wbi", side_effect=wbi):
                _data, method = check_feeds.fetch_bilibili_json("123", 3)

        self.assertEqual(method, "legacy")
        self.assertEqual(calls, ["legacy"])

    @mock.patch.dict(check_feeds.os.environ, {"BILIBILI_COOKIE": "SESSDATA=a; bili_jct=b"}, clear=True)
    def test_full_bilibili_cookie_is_supported(self) -> None:
        headers = check_feeds.bilibili_headers()
        self.assertEqual(headers["Cookie"], "SESSDATA=a; bili_jct=b")

    def test_dns_error_is_transient_network_error(self) -> None:
        error = urllib.error.URLError(socket.gaierror(8, "nodename nor servname provided"))
        self.assertTrue(check_feeds.is_transient_network_error(error))

    def test_http_error_is_not_transient_network_error(self) -> None:
        error = urllib.error.HTTPError("https://example.com", 404, "not found", {}, None)
        self.assertFalse(check_feeds.is_transient_network_error(error))

    @mock.patch.object(check_feeds, "write_cache")
    @mock.patch.object(check_feeds, "existing_inbox_urls", return_value=set())
    @mock.patch.object(check_feeds, "fetch_xml")
    @mock.patch.object(check_feeds, "load_cache", return_value={})
    @mock.patch.object(check_feeds, "load_sources")
    def test_podcast_dns_error_defers_without_failed_exit(
        self,
        load_sources,
        _load_cache,
        fetch_xml,
        _existing_urls,
        _write_cache,
    ) -> None:
        load_sources.return_value = [
            {
                "source_id": "podcast",
                "display_name": "Podcast",
                "type": "podcast",
                "feed_url": "https://example.invalid/feed.xml",
                "approved": True,
                "auto_check_updates": True,
            }
        ]
        fetch_xml.side_effect = urllib.error.URLError(
            socket.gaierror(8, "nodename nor servname provided")
        )

        stdout = io.StringIO()
        with mock.patch.object(check_feeds.sys, "argv", ["check_feeds.py", "--dry-run"]):
            with contextlib.redirect_stdout(stdout):
                code = check_feeds.main()

        output = stdout.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("source Podcast: network_unavailable_podcast", output)
        self.assertIn("defer Podcast: network unavailable during live update check", output)
        self.assertNotIn("fail Podcast", output)

    @mock.patch.object(check_feeds, "write_cache")
    @mock.patch.object(check_feeds, "existing_inbox_urls", return_value=set())
    @mock.patch.object(check_feeds, "load_cache", return_value={})
    @mock.patch.object(check_feeds, "load_sources")
    def test_irrelevant_titles_are_skipped_before_note_creation(
        self,
        load_sources,
        _load_cache,
        _existing_urls,
        _write_cache,
    ) -> None:
        load_sources.return_value = [
            {
                "source_id": "youtube",
                "display_name": "小Lin说",
                "type": "youtube",
                "feed_url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCilwQlk62k1z7aUEZPOB6yw",
                "approved": True,
                "auto_check_updates": True,
            }
        ]
        root = check_feeds.ET.fromstring(
            """<feed xmlns="http://www.w3.org/2005/Atom"
                xmlns:yt="http://www.youtube.com/xml/schemas/2015">
                <entry><yt:videoId>abc</yt:videoId><title>做自媒体6年了，我想说</title>
                <published>2026-07-24T00:00:00+00:00</published>
                <link rel="alternate" href="https://youtu.be/abc" /></entry>
                </feed>"""
        )
        with mock.patch.object(check_feeds, "fetch_xml", return_value=root):
            stdout = io.StringIO()
            with mock.patch.object(check_feeds.sys, "argv", ["check_feeds.py", "--dry-run"]):
                with contextlib.redirect_stdout(stdout):
                    code = check_feeds.main()

        output = stdout.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("skip irrelevant title 做自媒体6年了，我想说", output)
        self.assertNotIn("create _system/inbox/", output)

    @mock.patch.object(check_feeds, "write_cache")
    @mock.patch.object(check_feeds, "existing_inbox_urls", return_value=set())
    @mock.patch.object(check_feeds, "fetch_xml")
    @mock.patch.object(check_feeds, "load_cache")
    @mock.patch.object(check_feeds, "load_sources")
    def test_podcast_dns_error_uses_cached_items_when_available(
        self,
        load_sources,
        load_cache,
        fetch_xml,
        _existing_urls,
        _write_cache,
    ) -> None:
        load_sources.return_value = [
            {
                "source_id": "podcast",
                "display_name": "Podcast",
                "type": "podcast",
                "feed_url": "https://example.invalid/feed.xml",
                "approved": True,
                "auto_check_updates": True,
            }
        ]
        load_cache.return_value = {
            "podcast": {
                "last_success_at": "2026-07-24T00:00:00+00:00",
                "last_fetch_method": "live_podcast",
                "items": [
                    {
                        "source_type": "podcast",
                        "title": "Cached",
                        "creator": "Podcast",
                        "url": "https://example.invalid/cached",
                        "published": "2026-07-24T00:00:00+00:00",
                        "id": "cached",
                        "duration": "",
                        "description": "",
                    }
                ],
            }
        }
        fetch_xml.side_effect = urllib.error.URLError(
            socket.gaierror(8, "nodename nor servname provided")
        )

        stdout = io.StringIO()
        with mock.patch.object(check_feeds.sys, "argv", ["check_feeds.py", "--dry-run"]):
            with contextlib.redirect_stdout(stdout):
                code = check_feeds.main()

        output = stdout.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("source Podcast: cache_stale", output)
        self.assertIn("defer Podcast: network unavailable during live update check (using cached items", output)
        self.assertNotIn("fail Podcast", output)

    @mock.patch.object(check_feeds, "write_cache")
    @mock.patch.object(check_feeds, "existing_inbox_urls", return_value=set())
    @mock.patch.object(check_feeds, "fetch_xml")
    @mock.patch.object(check_feeds, "load_cache")
    @mock.patch.object(check_feeds, "load_sources")
    def test_legacy_cache_key_is_used_after_source_rename(
        self,
        load_sources,
        load_cache,
        fetch_xml,
        _existing_urls,
        _write_cache,
    ) -> None:
        load_sources.return_value = [
            {
                "source_id": "xiaolin_youtube",
                "legacy_source_ids": ["xiaolin_bilibili"],
                "display_name": "小Lin说",
                "type": "youtube",
                "feed_url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCilwQlk62k1z7aUEZPOB6yw",
                "approved": True,
                "auto_check_updates": True,
            }
        ]
        load_cache.return_value = {
            "xiaolin_bilibili": {
                "last_success_at": "2026-07-15T08:45:15+00:00",
                "last_fetch_method": "live_youtube_fallback",
                "items": [
                    {
                        "source_type": "youtube",
                        "title": "AI巨头们之间的资本混战，到底是个什么情况？",
                        "creator": "小Lin说",
                        "url": "https://www.youtube.com/watch?v=abc",
                        "published": "2026-07-15T00:00:00+00:00",
                        "updated": "2026-07-15T00:00:00+00:00",
                        "id": "abc",
                        "duration": "",
                        "description": "",
                    }
                ],
            }
        }
        fetch_xml.side_effect = urllib.error.URLError(
            socket.gaierror(8, "nodename nor servname provided")
        )

        stdout = io.StringIO()
        with mock.patch.object(check_feeds.sys, "argv", ["check_feeds.py", "--dry-run"]):
            with contextlib.redirect_stdout(stdout):
                code = check_feeds.main()

        output = stdout.getvalue()
        self.assertEqual(code, 0)
        self.assertIn("source 小Lin说: cache_stale", output)
        self.assertIn("create _system/inbox/2026-07-15-小lin说-ai巨头们之间的资本混战-到底是个什么情况.md", output)

    @mock.patch.object(check_feeds.time, "time", return_value=1_700_000_000)
    def test_wbi_signature_is_stable(self, _time) -> None:
        query = check_feeds.signed_wbi_params(
            {"mid": "123", "pn": 1},
            "7cd084941338484aae1ad9425b84077c",
            "4932caff0ff746eab6f01bf08b70ac45",
        )
        params = urllib.parse.parse_qs(query)
        self.assertEqual(params["wts"], ["1700000000"])
        self.assertRegex(params["w_rid"][0], r"^[0-9a-f]{32}$")


if __name__ == "__main__":
    unittest.main()
