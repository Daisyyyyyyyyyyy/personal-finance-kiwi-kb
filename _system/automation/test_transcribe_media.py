#!/usr/bin/env python3

from __future__ import annotations

import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import transcribe_media


class TranscribeMediaTests(unittest.TestCase):
    def test_gpu_is_default_with_explicit_cpu_fallback(self) -> None:
        parser = transcribe_media.build_parser()
        default_args = parser.parse_args(["note.md", "--model", "model.bin"])
        cpu_args = parser.parse_args(["note.md", "--model", "model.bin", "--cpu"])
        gpu_args = parser.parse_args(["note.md", "--model", "model.bin", "--gpu"])

        self.assertTrue(default_args.use_gpu)
        self.assertFalse(cpu_args.use_gpu)
        self.assertTrue(gpu_args.use_gpu)

    def test_transcribe_uses_gpu_threads_and_skips_srt_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            out_dir = Path(temp_dir)
            wav_path = out_dir / "audio.wav"
            model_path = out_dir / "model.bin"
            wav_path.write_bytes(b"audio")
            model_path.write_bytes(b"model")

            def fake_run(command: list[str], cwd: Path = transcribe_media.ROOT) -> None:
                (out_dir / "machine_transcript.txt").write_text("transcript", encoding="utf-8")

            with (
                mock.patch.object(transcribe_media.shutil, "which", return_value="/opt/homebrew/bin/whisper-cli"),
                mock.patch.object(transcribe_media, "run", side_effect=fake_run) as run,
            ):
                transcribe_media.transcribe(
                    wav_path, model_path, out_dir, "zh", True, "original", "", False, False, 8, False
                )

        command = run.call_args.args[0]
        self.assertNotIn("-ng", command)
        self.assertEqual(command[command.index("-t") + 1], "8")
        self.assertNotIn("-osrt", command)

    def test_cpu_fallback_disables_gpu(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            out_dir = Path(temp_dir)
            wav_path = out_dir / "audio.wav"
            model_path = out_dir / "model.bin"
            wav_path.write_bytes(b"audio")
            model_path.write_bytes(b"model")

            def fake_run(command: list[str], cwd: Path = transcribe_media.ROOT) -> None:
                (out_dir / "machine_transcript.txt").write_text("transcript", encoding="utf-8")

            with (
                mock.patch.object(transcribe_media.shutil, "which", return_value="/opt/homebrew/bin/whisper-cli"),
                mock.patch.object(transcribe_media, "run", side_effect=fake_run) as run,
            ):
                transcribe_media.transcribe(
                    wav_path, model_path, out_dir, "zh", False, "original", "", False, False, 4, True
                )

        command = run.call_args.args[0]
        self.assertIn("-ng", command)
        self.assertIn("-osrt", command)

    def test_youtube_download_uses_path_command_without_bundled_binary(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            out_dir = Path(temp_dir)

            def fake_run(command: list[str], cwd: Path = transcribe_media.ROOT) -> None:
                self.assertEqual(command[0], "/usr/local/bin/yt-dlp")
                (out_dir / "audio.m4a").write_bytes(b"audio")

            with (
                mock.patch.object(transcribe_media, "YTDLP", out_dir / "missing-yt-dlp"),
                mock.patch.object(
                    transcribe_media.shutil,
                    "which",
                    side_effect=lambda name: "/usr/local/bin/yt-dlp" if name == "yt-dlp" else None,
                ),
                mock.patch.object(transcribe_media, "run", side_effect=fake_run),
            ):
                result = transcribe_media.download_youtube_audio(
                    "url: https://www.youtube.com/watch?v=demo\n",
                    out_dir,
                )

        self.assertEqual(result.name, "audio.m4a")

    def test_audio_conversion_prefers_ffmpeg(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "audio.m4a"
            target = Path(temp_dir) / "audio.wav"
            source.write_bytes(b"audio")
            with (
                mock.patch.object(transcribe_media, "ffmpeg_executable", return_value="/tmp/ffmpeg"),
                mock.patch.object(transcribe_media, "run") as run,
            ):
                transcribe_media.convert_to_wav(source, target)

        command = run.call_args.args[0]
        self.assertEqual(command[0], "/tmp/ffmpeg")
        self.assertIn("16000", command)
        self.assertIn("pcm_s16le", command)

    def test_opencc_normalizes_simplified_chinese(self) -> None:
        class FakeOpenCC:
            def __init__(self, config: str):
                self.config = config

            def convert(self, text: str) -> str:
                return text.replace("學", "学").replace("習", "习")

        module = types.SimpleNamespace(OpenCC=FakeOpenCC)
        with mock.patch.dict("sys.modules", {"opencc": module}):
            result = transcribe_media.convert_to_simplified("學習")

        self.assertEqual(result, "学习")


if __name__ == "__main__":
    unittest.main()
