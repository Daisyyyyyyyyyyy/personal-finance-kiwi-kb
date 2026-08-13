# Transcript Workflow Reference

Default order:

1. Official transcript/caption.
2. Local Whisper fallback.
3. API ASR fallback only with user approval.

Local Whisper is recommended when:

- The source is long-form audio/video.
- Privacy matters.
- The user wants predictable background processing.
- API chunk limits would make the job slow or fragile.
- The user wants transcription to be fully free after the one-time local model download.

API ASR can be useful when:

- The audio is short.
- The user does not want to download a model.
- The user accepts sending audio chunks to a third party.

Suggested local model defaults:

| Model | Use case |
|---|---|
| `ggml-base.bin` | lightest beginner setup |
| `ggml-small.bin` | recommended balance |
| `ggml-medium.bin` | better quality, slower |

The agent should explain model tradeoffs before installing or downloading anything.

Install the vault-local media helpers first:

```bash
python3 _system/repo/scripts/install_media_tools.py --vault <vault-path>
```

This installs yt-dlp, an ffmpeg binary, and OpenCC under `_system/automation/.vendor/`. The directory is local-only and must stay out of git.

Use `_system/repo/scripts/install_whisper_model.py` to download a model into the target vault:

```bash
python3 _system/repo/scripts/install_whisper_model.py --vault <vault-path> --model ggml-small.bin
```

The model should live under `_system/automation/models/` in the user's local vault and must stay out of git.

Local transcription uses whisper.cpp GPU acceleration by default (Metal on supported Apple hardware), with up to 8 CPU assist threads. Use `--cpu` only as a compatibility fallback. The default output is `transcript.md`; add `--srt` only when timestamped subtitles are required.

After a transcript becomes available, daily intake returns it in `knowledge_growth_candidates` until the agent completes source-note creation, Topic Absorption, index/Home/log updates, and marks only `ingested: true`. Failed writeback leaves it queued; `consumed` and `reflected` never change automatically.
