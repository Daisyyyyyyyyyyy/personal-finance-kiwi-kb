---
type: automation-plan
title: RSS and Transcript Intake Plan
status: active_design
updated: 2026-07-29
---

# RSS and Transcript Intake Plan

Goal: automatically detect updates from user-approved podcast, YouTube, and Bilibili sources, create reviewable inbox notes, grow the kiwi/wiki layer from approved raw material, and remind the user to consume and reflect for real learning.

## Non-Negotiable Boundary

Automation may discover, prepare, pre-read, and synthesize approved material. It may not mark human learning as complete.

```text
feed update -> inbox note -> transcript/raw -> source card -> kiwi/wiki pre-synthesis -> study plan -> user consumes -> user reflects -> human-validated wiki update
```

## Intake States

| State | Meaning | Who can change it |
|---|---|---|
| `candidate` | Discovered from an unapproved source. | Agent can create; user must approve. |
| `inbox` | Collected from approved source but not yet consumed. | Agent can create. |
| `queued` | User intends to consume it. | User or agent at user's instruction. |
| `kiwi_ready` | Agent has synthesized approved raw material into source cards/topic drafts for study. | Agent. |
| `consumed` | User has listened/watched/read. | User only. |
| `reflected` | User has written a short note. | User only, or agent transcribes user's note. |
| `ingested` | Agent integrated it into `wiki/`; this does not mean the user has learned it. | Agent. |

## Phase 1: Manual-Plus Workflow

Use this before building scripts:

1. User drops a link, RSS item, transcript, or PDF into `_system/inbox/`.
2. Agent checks whether the source is approved in `_system/raw/source_registry.md`.
3. Agent creates a normalized source note from `_system/templates/source_note.template.md`.
4. Agent moves or copies approved material into `_system/raw/`.
5. Agent creates or updates `_system/source_cards/` and `wiki/topics/` as clearly labeled AI synthesis.
6. Agent updates the study plan to push the user toward consumption and reflection.
7. User consumes the material and fills `My Note`.
8. Agent revises source cards/topic pages to mark human-validated takeaways.

## Phase 2: Feed Watcher / Daily Intake

Daily script behavior:

1. Read approved feeds from `_system/raw/source_registry.md` or a separate config file.
2. Check RSS/YouTube/Bilibili source pages for new items.
3. For each new item, create an inbox note with metadata:
   - title
   - creator
   - published date
   - URL
   - source registry link
   - status: `inbox`
4. Do not overwrite existing inbox notes.
5. Process transcript-ready items whose inbox note still has `ingested: false`.
6. Generate/update the grouped wiki note and complete Topic Absorption in the same task.
7. Update topics, `_system/navigation/index.md`, `00_Home.md`, and `_system/logs/log.md`.
8. Set `ingested: true` only after all knowledge-layer writes succeed. Never change `consumed/reflected`.

V1 implementation:

- Config: `_system/automation/sources.json`
- Script: `_system/automation/check_feeds.py`
- Dry run: `python3 _system/automation/check_feeds.py --dry-run`
- Create latest inbox note per source: `python3 _system/automation/check_feeds.py --limit 1`
- Daily orchestrator: `python3 _system/automation/daily_intake.py`
- Fast feed/WeRead run without long transcription: `python3 _system/automation/daily_intake.py --skip-transcripts`
- The runner JSON includes at most two `knowledge_growth_candidates` by default. Items remain eligible until the agent successfully marks them ingested, so failed writeback retries later.
- Cadence: every 24h.
- Bilibili sources currently create inbox notes only; transcript automation remains podcast/YouTube-focused unless a dedicated Bilibili transcript path is added later.
- Bilibili uses the official legacy space API first, with signed WBI as fallback. A configured `fallback_feed_url` may point to the same creator's approved YouTube Atom feed for cross-region resilience; a successful result is cached for up to seven days of degraded operation.
- DNS or outbound connectivity failures should be reported as explicit `defer` statuses such as `network_unavailable_podcast`, not hard failures. Configuration, parser, and API-shape errors should still fail loudly.
- A macOS Codex scheduled run with Seatbelt network access disabled is a permission misconfiguration, not an ordinary feed outage. Fail before changing state and point to `.codex/rules/personal-finance-kb.rules`.
- Optional local override: set a full `BILIBILI_COOKIE` in the scheduler environment when Bilibili applies anonymous risk control. `BILIBILI_SESSDATA` alone remains supported, but the full browser cookie is more stable. Never commit cookies.

## Phase 3: Transcript Fetch

Podcast:

- Prefer official transcript if linked in the episode notes.
- If no official transcript exists for an approved source, automatically run local Whisper transcription.

YouTube:

- Prefer official captions/subtitles when available.
- If captions are unavailable for an approved source, automatically download audio and run local Whisper transcription.

Detailed policy: `_system/automation/transcript_policy.md`.

V1 transcript fetch:

- Script: `_system/automation/fetch_transcript.py`
- Example: `python3 _system/automation/fetch_transcript.py _system/inbox/2026-07-01-xiaolin-ai-capital-war.md --write`
- The script does not download audio/video. It only fetches official/public transcript metadata or captions.

Local transcription:

- Script: `_system/automation/transcribe_media.py`
- Fresh-vault tools: `python3 _system/automation/install_media_tools.py --vault .`
- Example: `python3 _system/automation/transcribe_media.py _system/inbox/2026-07-02-olga-96-财富小课堂.md --model _system/automation/models/ggml-small.bin --write`
- This downloads audio into `_system/raw/` and runs local whisper.cpp.
- Default local transcription uses the whisper.cpp GPU backend (Metal on supported Apple hardware) with up to 8 CPU assist threads. Use `--cpu` only if the GPU backend is unavailable or unstable.
- `transcript.md` is always written; pass `--srt` only when timestamped subtitles are needed.
- Default local transcription writes Simplified Chinese output; use `--script original` only when preserving Whisper's raw script choice matters.
- Speaker diarization is not enabled by default. Use `--diarize` only for stereo audio with speakers separated by channel, and treat the result as machine-labeled.
- YouTube download uses yt-dlp from PATH, the legacy bundled binary, or project-local Python packages. Audio conversion uses system `ffmpeg` when available, otherwise project-local `imageio-ffmpeg`; macOS `afconvert` remains a fallback.

GLM-ASR transcription:

- Script: `_system/automation/transcribe_glm_asr.py`
- Probe first: `python3 _system/automation/transcribe_glm_asr.py _system/inbox/2026-07-02-olga-96-财富小课堂.md --probe-only`
- Full run after a successful probe: `python3 _system/automation/transcribe_glm_asr.py _system/inbox/2026-07-02-olga-96-财富小课堂.md --write`
- Local key file option: copy `.env.example` to `.env` and fill `GLM_API_KEY`.
- This uses local audio chunks and sends each chunk to GLM-ASR-2512.
- If probe falls back to very short chunks, queue the job for background processing or prefer local whisper.cpp.
- Current default recommendation for long podcast/video intake is local whisper.cpp, with GLM-ASR kept as an optional API fallback.

## Phase 4: Reminder

Reminder note format:

```md
## Pending Consumption

- [ ] Listen/watch/read: title
- [ ] Add 3-5 sentence note
- [ ] Compare your understanding with the AI pre-synthesis
- [ ] Ask Codex to mark human-validated takeaways and update the topic wiki
```

## Proposed Config Fields

Each approved source should have:

```yaml
source_id:
display_name:
type: podcast | youtube | bilibili | rss | book
feed_url:
channel_url:
fallback_feed_url: # optional, same approved creator on another platform
approved: true
auto_check_updates: true
auto_create_inbox_note: true
auto_fetch_transcript: always
requires_human_reflection: true
allow_kiwi_preread: true
```

## Open Decisions

- Guided setup should collect user-approved podcast RSS feeds.
- Guided setup should collect user-approved YouTube channel feed URLs.
- Transcript fetching policy: official transcripts/captions first; local Whisper fallback for approved podcast/YouTube sources.
- Reminder landing page chosen for v1: `_system/inbox/pending.md`.

## Book Intake Rule

- Books use a book-level source card by default.
- Chapter-level source cards may be created from approved user-provided book material before the user reads them, but must be labeled as AI pre-read synthesis.
- Do not summarize an unread full book as human-learned knowledge.
- Topic wiki updates should cite chapter cards and raw book metadata where possible.
- The study plan should point the user to the highest-leverage chapters and ask them to compare their own understanding with the kiwi synthesis.

## WeRead Highlight Intake Rule

- `_system/raw/source_registry.md` is the only approval gate for book highlights. A book appearing on the WeRead shelf does not make it a trusted source.
- When the user approves a book, reconcile the Weread whitelist with `python3 _system/automation/sync_weread_whitelist.py --write`.
- The reconciliation matches the approved title against the local Weread catalog. If the book is present, its `bookId` is added to the plugin whitelist and its highlights can sync. If it is absent, report that no WeRead copy was found and wait for EPUB or another user-provided input.
- Keep the plugin in `whitelist` mode. Do not sync the entire bookshelf by default.
- WeRead plugin exports should land in `_system/inbox/weread/` first because plugin sync files may be refreshed or overwritten.
- Daily intake must ignore exports that do not match an approved book, even if the plugin produced them before whitelist mode was enabled.
- Before using highlights for durable knowledge work, create an immutable raw snapshot under the relevant book folder.
- Daily intake monitors changed WeRead export files and creates raw snapshots automatically.
- Highlights can count as `attention_signal` and may support `human_consumed` for the covered chapter.
- Highlights alone do not count as `human_reflected`.
- User comments in WeRead can be preserved as reflection candidates, but Codex should ask for confirmation before marking them as `human-validated`.
