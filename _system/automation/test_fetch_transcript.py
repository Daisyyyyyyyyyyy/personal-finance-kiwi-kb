#!/usr/bin/env python3
"""Regression tests for transcript fetch failure handling."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import socket
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock


MODULE_PATH = Path(__file__).with_name("fetch_transcript.py")
SPEC = importlib.util.spec_from_file_location("fetch_transcript", MODULE_PATH)
assert SPEC and SPEC.loader
fetch_transcript = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fetch_transcript)


class FetchTranscriptTests(unittest.TestCase):
    def test_dns_error_is_transient_network_error(self) -> None:
        error = urllib.error.URLError(socket.gaierror(8, "nodename nor servname provided"))
        self.assertTrue(fetch_transcript.is_transient_network_error(error))

    def test_http_error_is_not_transient_network_error(self) -> None:
        error = urllib.error.HTTPError("https://example.com", 404, "not found", {}, None)
        self.assertFalse(fetch_transcript.is_transient_network_error(error))

    @mock.patch.object(fetch_transcript, "request_text")
    def test_main_defers_on_transient_network_error(self, request_text) -> None:
        request_text.side_effect = urllib.error.URLError(
            socket.gaierror(8, "nodename nor servname provided")
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            note_path = Path(tmpdir) / "sample.md"
            note_path.write_text(
                "\n".join(
                    [
                        "---",
                        "type: source-note",
                        "source_type: podcast",
                        'title: "Sample"',
                        'creator: "Creator"',
                        "url: https://example.invalid/episode",
                        "---",
                        "",
                        "# Sample",
                        "",
                    ]
                ),
                encoding="utf-8",
            )
            stdout = io.StringIO()
            with mock.patch.object(
                fetch_transcript.sys,
                "argv",
                ["fetch_transcript.py", str(note_path), "--write"],
            ):
                with contextlib.redirect_stdout(stdout):
                    code = fetch_transcript.main()

            updated = note_path.read_text(encoding="utf-8")

        self.assertEqual(code, 0)
        self.assertIn("transcript fetch deferred: network unavailable", stdout.getvalue())
        self.assertNotIn("Traceback", stdout.getvalue())
        self.assertIn("transcript_status: transcript_fetch_deferred", updated)
        self.assertIn("Official transcript fetch deferred because the network was unavailable.", updated)


if __name__ == "__main__":
    unittest.main()
