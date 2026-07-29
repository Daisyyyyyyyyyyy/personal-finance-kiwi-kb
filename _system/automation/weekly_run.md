---
type: automation-runbook
title: Weekly Knowledge Base Runbook
status: draft
updated: 2026-07-09
---

# Weekly Knowledge Base Runbook

This runbook defines the recurring operating loop for the self-growing personal finance knowledge base.

## Cadence

| Job | Cadence | Command | Human approval needed? |
|---|---:|---|---|
| Daily intake | every 24h | `python3 _system/automation/daily_intake.py` | no, for approved sources |
| Weekly health check | weekly | `python3 _system/automation/health_check.py --write` | no |
| Weekly growth review | weekly | Codex reviews ready _system/raw/source cards and updates `00_Home.md`, `_system/navigation/roadmap.md`, and `wiki/notes/` | no for AI drafts; yes for human learning status |
| Monthly dashboard review | monthly | Codex reviews `profile/` and `dashboard/` assumptions | yes for private changes and financial decisions |

## Daily Intake

Purpose: make approved source updates ready before the user feels like learning.

Daily intake runs every 24h by default. It is safe to trigger more often, but the script will skip work unless `--force` is passed.

```bash
python3 _system/automation/daily_intake.py
```

Behavior:

1. Poll approved RSS/YouTube feeds from `_system/automation/sources.json`.
2. Create inbox notes for new items.
3. Fetch official transcript/captions when available.
4. If official transcript/captions are unavailable and the source has `auto_fetch_transcript: "always"`, run local Whisper transcription.
5. Monitor `_system/inbox/weread/` for changed WeRead export files and snapshot them into `_system/raw/books/{book}/`.
6. Update `_system/automation/state.json`.
7. Append a short entry to `_system/logs/log.md`.

Boundaries:

- Only approved sources can proceed past inbox.
- Machine transcripts are labeled `machine_transcript`.
- The job never marks `consumed` or `reflected`.

## Weekly Health Check

Purpose: keep the vault structurally healthy.

```bash
python3 _system/automation/health_check.py --write
```

Checks:

- Broken wikilinks.
- Orphan topic pages.
- Raw books without source cards.
- Source cards with missing raw references.
- Inbox items stuck longer than 7 days.
- Items marked consumed but not reflected.
- Dashboard assumptions still blank or `to choose`.
- Topic pages without source links.

Output:

- `_system/health/YYYY-MM-DD-health-check.md`
- append-only summary in `_system/logs/log.md`

## Weekly Growth Review

Purpose: turn prepared _system/raw/source material into a small, useful study plan.

Codex should:

1. Read the newest health report.
2. Read `_system/inbox/pending.md`.
3. Read `00_Home.md` and `_system/navigation/roadmap.md`.
4. Pick at most 1-2 learning tasks for the week.
5. Create or update source cards only for approved raw material.
6. Update topic pages as `ai_draft`, `kiwi_ready`, `human_consumed`, or `human_reflected` according to evidence.

Do not:

- Mark the user as having consumed/reflected unless the user says so or writes notes.
- Add new trusted sources without explicit user approval.
- Turn investment guardrails into active investing instructions before Hong Kong product/account localization is done.

## Monthly Dashboard Review

Purpose: keep private financial assumptions fresh.

Review:

- Monthly expense upload, when provided.
- Emergency fund progress.
- Expected return and inflation assumptions.
- FIRE number and savings rate.
- Investing guardrails and drawdown tolerance.
- Whether personal circumstances changed.

## Suggested Scheduler

The recurring jobs are installed as Codex app automations:

| Automation | ID | Status |
|---|---|---|
| Personal Finance KB - Daily Intake | `personal-finance-kb-daily-intake` | active |
| Personal Finance KB - Weekly Health Check | `personal-finance-kb-weekly-health-check` | active |
| Personal Finance KB - Weekly Growth Review | `personal-finance-kb-weekly-growth-review` | active |

Manual fallback:

```bash
python3 _system/automation/daily_intake.py --force
python3 _system/automation/health_check.py --write
```

## Current Decisions

- Intake monitor cadence: every 24h.
- Podcast and YouTube approved sources: always auto-get transcript.
- Transcript order: official transcript/caption first, local Whisper fallback second.
- WeRead automation: monitor export files and snapshot changed files into raw; do not rely on fragile UI automation as the default backend.
