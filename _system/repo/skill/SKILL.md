---
name: personal-finance-kiwi-kb
description: "Create, initialize, and maintain a local-first Obsidian personal finance knowledge base inspired by Karpathy's llm-wiki/kiwi pattern. Use when the user wants to build a self-growing finance KB, collect trusted YouTube/podcast/book sources, generate source notes and topic pages, run transcript intake with local Whisper or API ASR, maintain learning progress, or package the vault for sharing."
---

# Personal Finance Kiwi KB

Use this skill to help a user create and operate a local-first personal finance knowledge base in Obsidian. The human owns source selection, learning, reflection, and financial decisions. The agent may collect approved sources, transcribe, pre-read, synthesize, cross-link, and maintain the wiki layer.

## First-Run Welcome

When first triggered, briefly explain:

> I can help you create a local Obsidian personal finance knowledge base that grows from sources you approve. I will ask which YouTube channels, podcast feeds, and books you trust; how often you want updates; and whether transcripts should use official captions, local Whisper, or an API fallback.

Then ask for the vault path or use the current working directory if it already contains `_system/repo/vault-template/` or `00_Home.md`.

## Guided Setup

Collect these parameters from the user:

- Target vault folder.
- Main language: default Simplified Chinese.
- YouTube channels: display name plus channel URL or RSS feed URL.
- Podcast feeds: display name plus RSS URL.
- Books: title, author/creator, and whether the user already owns an EPUB/PDF/WeRead highlights.
- Update cadence: default every 24h.
- Transcript policy:
  - `local_whisper`: recommended for privacy-first long audio/video.
  - `api_fallback`: official transcript first, API ASR only with explicit user approval.
  - `metadata_only`: collect feed metadata but do not auto-transcribe.
- Local model preference:
  - `ggml-base.bin`: lighter/faster, lower accuracy.
  - `ggml-small.bin`: recommended default.
  - `ggml-medium.bin`: slower, better quality if the machine can handle it.

If this repo is available, run:

```bash
python3 _system/repo/scripts/init_personal_finance_kb.py --vault _system/repo/vault-template --force
```

Use the user's actual vault path instead of `vault-template` when initializing a real vault.

When the user chooses `local_whisper`, the setup should offer to download the default `ggml-small.bin` model through:

```bash
python3 _system/repo/scripts/install_media_tools.py --vault <vault-path>
python3 _system/repo/scripts/install_whisper_model.py --vault <vault-path> --model ggml-small.bin
```

Explain that the media installer provides vault-local yt-dlp, ffmpeg, and OpenCC. Once the model is downloaded, transcription can run on the user's machine without ASR API usage fees. Do not commit vendored dependencies or model binaries.

## Vault Structure

Expected structure:

```text
00_Home.md
wiki/notes/
wiki/topics/
dashboard/
profile/
_system/raw/
_system/inbox/
_system/source_cards/
_system/templates/
_system/automation/
```

Human-facing:

- `00_Home.md`: overview, resource progress, current status, open loops.
- `wiki/notes/`: source-level notes and high-reuse query notes.
- `wiki/topics/`: cross-source topic pages.
- `dashboard/`: calculators and guardrails.
- `profile/`: financial profile, private by default unless explicitly sample.

Backend:

- `_system/raw/`: approved raw/source material, local-only.
- `_system/inbox/`: detected or dropped candidate items.
- `_system/source_cards/`: provenance cards for the agent.
- `_system/automation/`: scripts and local config.

## Operating Rules

- Never add a trusted source without explicit user approval.
- Treat the source registry as the only approval gate for WeRead. Keep the plugin in whitelist mode; when a book is approved, match it against the user's shelf and sync highlights only for that book into `_system/inbox/weread/`. If no shelf match exists, wait for EPUB or another user-provided input.
- Never enter, inspect, create, push to, list, or otherwise interact with any GitHub organization, work organization, enterprise workspace, or work-owned repository. For GitHub actions, operate only under the explicitly named personal account.
- Never mark `consumed` or `reflected` unless the user says they watched/read/listened or wrote reflection.
- Keep raw sources local. Do not publish EPUBs, PDFs, audio, video, or full transcripts.
- Use official transcript/captions first.
- Use local Whisper fallback for long audio/video when privacy matters.
- Use API ASR only when the user explicitly accepts sending chunks to a third party.
- Source notes should be paraphrased study aids, not substitutes for the original work.
- Topic pages should integrate across sources and preserve disagreements.
- Financial output is educational, not professional financial advice.

## Source Note Shape

For each podcast episode, YouTube video, article, or book:

```text
Source
TLDR
Mindmap
Outline & Conclusions
Human Reflection
Contributes To Topics
```

Keep `TLDR`, `Mindmap`, and `Outline & Conclusions` source-only. User opinions and personal implications belong in `Human Reflection`, `profile/`, `dashboard/`, or clearly labeled synthesis.

## Topic Page Shape

Use:

```text
Definition
Why It Matters
Cross-Source Synthesis
Source Perspectives
Human-Validated Takeaways
Needs Verification / Open Questions
Related Topics
Contributing Notes
```

## Transcript Setup

Recommended default:

1. Fetch official captions/transcripts if available.
2. If unavailable, use local Whisper with `ggml-small.bin`.
3. Keep API ASR as optional fallback for users who accept privacy tradeoffs.

When a local model is missing, explain the tradeoff before installing/downloading:

- Local model: more private, predictable for long media, may be slower and uses disk/CPU.
- API ASR: no model download, can be faster for short clips, sends audio to a third party, may need chunking and rate-limit handling.

## Maintenance Loop

Daily:

- Poll approved feeds.
- Reconcile approved books with the WeRead whitelist when the source registry changes. Use `_system/automation/sync_weread_whitelist.py --write` when available; use the plugin book selector only for approved titles that are not yet in the local catalog.
- Create inbox notes for new items.
- Fetch transcript/captions or mark transcription needs.
- Read `knowledge_growth_candidates` from the runner output. For each candidate, create/update the grouped source note, complete Topic Absorption, and update `_system/navigation/index.md`, `00_Home.md`, and `_system/logs/log.md`.
- Set the inbox item to `ingested: true` only after every required knowledge-layer write succeeds. For an unconsumed item use `kiwi_ready` / `ai_draft`; if it was already consumed or reflected, preserve that higher human status instead. Leave `ingested: false` on failure so it retries later.
- Never change `consumed` or `reflected` during automation.
- For a 24h runner, prefer a local scheduler: macOS `launchd`, Linux `cron`/systemd timer, or Codex automation when available. The runner should call the vault's `_system/automation/daily_intake.py` against approved sources only.
- When creating a Codex scheduled task, verify that `.codex/rules/personal-finance-kb.rules` is installed, tell the user to trust the vault and restart Codex once, and make the task prompt explicitly run `python3 automation/daily_intake.py` outside the network-disabled sandbox. If the runner returns the sandbox `execution_error`, retry the same approved command once outside the sandbox.

Weekly:

- Run health check.
- Choose at most 1-2 learning tasks.
- Update `00_Home.md`, source notes, and topic pages.

Monthly:

- Review profile/dashboard assumptions only with user approval.
- Process uploaded expense records if provided.

## Packaging For Sharing

Before publishing:

- Ensure `.env` and API keys are ignored.
- Keep the active `_system/raw/source_registry.md` local; publish only the blank example/template.
- Do not include raw books, audio, video, or full transcripts.
- Do not include local Whisper models or vendored dependencies.
- Keep `_system/repo/vault-template/` clean and generic.
- Keep `_system/repo/skill/` small and instruction-focused.
- Put detailed rules in `_system/repo/references/` only when needed.
- Run `_system/repo/scripts/check_public_release.py` before publishing.

For smoother Codex installation, keep the skill folder self-contained and point users to install from the repo path:

```text
Install the skill from Daisyyyyyyyyyyy/personal-finance-kiwi-kb, folder _system/repo/skill.
```

After installation, users should be able to trigger it with: "Use the personal-finance-kiwi-kb skill to initialize my personal finance vault."
