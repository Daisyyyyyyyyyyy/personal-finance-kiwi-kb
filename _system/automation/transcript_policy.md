---
type: policy
title: Transcript Policy
status: active
updated: 2026-07-08
---

# Transcript Policy

Transcripts are required raw material for full ingestion. If an official transcript/caption is unavailable, the item must be marked as `needs_transcription` and routed to a user-approved transcription path before detailed wiki synthesis.

## Raw Completeness Levels

Use `raw_completeness` in source notes:

| Value | Meaning | Good enough for wiki ingest? |
|---|---|---|
| `metadata_only` | Only title, URL, creator, and dates are available. | No, unless user adds substantial notes. |
| `show_notes_only` | RSS/video description, timestamps, and official show notes are available. | Yes for light indexing; not enough for detailed claims. |
| `official_transcript` | Creator/platform-provided transcript or captions are available. | Yes. |
| `official_caption` | Platform-provided captions/subtitles are available. | Yes. |
| `user_notes` | User created notes while reading/listening/watching. | Yes, especially for learning-loop ingest. |
| `machine_transcript` | Audio/video was transcribed by a tool. | Yes, but must be labeled and may need spot checks. |
| `needs_transcription` | Official transcript was not publicly available and transcription is required. | No. |

## Preferred Order

1. Official transcript or official captions.
2. Official RSS/show notes and timestamps.
3. User's listening/watching notes.
4. User-approved machine transcription.
5. Machine summary only as a helper, never as source truth.

## Podcast Sources

For podcast episodes:

- Use RSS metadata and show notes as raw material.
- If the RSS feed does not include a transcript, set `transcript_status: unavailable_in_feed`.
- If the platform page exposes transcript metadata but not text, record a transcript probe.
- If transcript text cannot be fetched, set `transcript_status: needs_transcription`.
- Do not download audio or run transcription unless the user explicitly approves that transcription method.

## YouTube Sources

For YouTube videos:

- First check official captions/subtitles.
- If public caption endpoints return no tracks, set `transcript_status: official_caption_unavailable`.
- If no official captions are returned, set `transcript_status: needs_transcription`.
- Do not download audio/video unless the user explicitly approves that transcription method.
- RSS descriptions and chapters can support light indexing, but detailed wiki claims should wait for official captions or approved transcription.

## Ingest Rule

When `raw_completeness` is only `show_notes_only` or `needs_transcription`, wiki updates should be conservative:

- Create source cards only if useful.
- Prefer "the episode/video frames the topic as..." over detailed claims.
- Do not quote or attribute exact arguments unless present in show notes or user notes.
- Do not integrate into core topic pages until transcript exists, unless the user explicitly asks for a light index entry.

## V1 Tooling

- Fetch official transcript/caption probe: `python3 _system/automation/fetch_transcript.py <inbox-note> --write`
- YouTube: uses public timedtext caption endpoints.
- Xiaoyuzhou: reads public episode page metadata and records transcript probes.
- Local machine transcription: `python3 _system/automation/transcribe_media.py <inbox-note> --model <model-path> --write`
- Local runs use whisper.cpp GPU acceleration by default (Metal on supported Apple hardware), up to 8 CPU assist threads, and write `transcript.md`. Use `--cpu` only as a compatibility fallback and `--srt` only when timestamped subtitles are needed.
- Machine transcription is separate because it downloads audio and requires local tools.
- Local transcription defaults to Simplified Chinese output. Use `--script original` to preserve Whisper's original script choice.
- Existing Traditional Chinese machine transcripts can get a companion file with `python3 _system/automation/simplify_transcript.py <raw-source-folder>`.
- For YouTube `.webm` audio, use system `ffmpeg` or the project-local `imageio-ffmpeg` fallback to convert audio to wav before whisper.cpp.
- GLM-ASR transcription: `GLM_API_KEY=... python3 _system/automation/transcribe_glm_asr.py <inbox-note> --write`
- Or place `GLM_API_KEY="..."` in local `.env`.
- GLM-ASR requires chunking because the API limit is file size <= 25 MB and duration <= 30 seconds per request.
- Default GLM-ASR behavior should probe chunk sizes from long to short (`30,25,20,15,10,5`) and stop at the longest stable size.
- Use `--probe-only` before long jobs. If only short chunks are stable, treat GLM-ASR as a background job rather than an interactive step.
- Use `--timeout` and `--connect-timeout` to bound per-chunk waiting time. Failed chunks must be cached as `.error.txt`, separate from successful transcript text.

## Local Transcription Requirements

Recommended local stack:

- `_system/automation/bin/yt-dlp` for YouTube audio download.
- macOS `afconvert` for local audio conversion.
- Homebrew `whisper-cpp` for local transcription.
- A local whisper.cpp model file under `_system/automation/models/`.

Use local transcription for items marked `transcript_status: needs_transcription` or `official_transcript_metadata_found` when public transcript text is unavailable.

## Speaker Attribution

Whisper transcribes speech to text; it is not a reliable general-purpose speaker diarization model.

- `whisper.cpp --diarize` can help only when speakers are separated by stereo channel.
- `--tinydiarize` requires a compatible diarization-capable model and should be treated as experimental.
- For mixed podcast/YouTube audio, do not label speakers as fact unless a dedicated diarization model, official transcript, or human review supports it.
- A speaker-labeled transcript produced by an LLM or heuristic must be saved as a clearly labeled companion draft, not as raw source truth.

## Recommended Strategy

1. Try official transcript/captions first.
2. If official transcript is unavailable, run a short GLM-ASR probe when the user is comfortable sending audio chunks to the API.
3. Use local whisper.cpp as the more predictable fallback for long audio, private material, or cases where GLM-ASR falls back to very short chunks.
4. Save local transcripts in Simplified Chinese by default for this vault.
5. Always mark machine-generated transcripts as `machine_transcript` or `glm_asr`; do not label them as official transcripts.

## Sample Benchmark Notes

In one long-form podcast benchmark of about 28 minutes:

- GLM-ASR probe with `--timeout 35 --connect-timeout 8 --retries 0` found 30s, 25s, 20s, 15s, and 10s chunks unstable on the first two chunks; 5s cached chunks were stable.
- GLM-ASR at 5s would require 338 requests for this 28-minute episode, so it should not be used as an interactive full-transcription default.
- The previous CPU-only benchmark took about 14m49s for a 28-minute episode. GPU acceleration is now the default; benchmark the full file on the target machine because speed varies with hardware, audio complexity, and model settings.

## Future Options

- Add a captions-only tool to fetch official YouTube subtitles when available.
- Add user-approved local speech-to-text for selected podcast episodes.
- Add user-approved API transcription for selected episodes.
- Keep a cost/privacy log for any transcription method that sends audio to a third-party service.
