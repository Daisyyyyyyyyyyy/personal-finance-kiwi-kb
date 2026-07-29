---
type: policy
title: Media Retention Policy
status: draft
updated: 2026-07-08
---

# Media Retention Policy

This vault keeps raw material useful for learning, traceability, and future reprocessing, but large media files are not the long-term knowledge object.

## Retention Tiers

| Tier | Keep? | Examples | Why |
|---|---|---|---|
| Source metadata | Always | inbox note, `source.md`, original URL | Provenance and source sovereignty. |
| Transcript material | Always | `transcript.md`, cleaned transcript, SRT | Searchable raw text and time-based review. |
| Source card | Always once created | `_system/source_cards/*.md` | Bridge from raw source to wiki topics. |
| Human reflection | Always | `my_note.md`, inbox `My Note` | Learning loop evidence. |
| Original media | Keep during early pipeline | `audio.m4a`, `audio.webm` | Re-run ASR, audit transcript, test diarization. |
| Rebuildable media | Optional after pipeline stabilizes | `audio.wav` converted from webm/m4a | Can be regenerated from original media. |
| Temporary artifacts | Deleteable | chunks, `.part`, failed caches | Operational noise. |

## Current Project Rule

During the early build phase, keep original media and converted WAV files after transcription. Revisit cleanup only after:

- transcript exists,
- cleaned transcript exists when needed,
- source card exists,
- the intake scripts have been stable across podcast and YouTube sources.

## Future Cleanup Rule

When storage becomes a concern:

1. Keep metadata, transcript, cleaned transcript, SRT, source card, and human reflection.
2. Keep original URL so media can be revisited.
3. Delete temporary chunks and partial downloads.
4. Delete converted WAV first, because it is usually rebuildable.
5. Delete original media only after explicit user approval.
