# Personal Finance Knowledge Base Agent Rules

This vault is a local-first, Obsidian-compatible personal finance knowledge base inspired by Karpathy's llm-wiki pattern.

The human owns source selection, financial decisions, and learning. The agent may read ahead, synthesize, cross-link, and grow the kiwi/wiki layer from approved raw sources, but it must not pretend that the human has internalized material before the human has consumed and reflected on it.

## Language Policy

- The main reader-facing language of this vault is Simplified Chinese.
- Keep established technical and financial terms in English when translation would be awkward or less precise, including Codex, Obsidian, wiki, kiwi, raw, source, topic, note, dashboard, profile, FIRE, ETF, DCA, API, prompt, workflow, status, and YAML keys.
- User-facing notes, topic pages, dashboards, roadmap text, and Home content should default to Simplified Chinese.
- File/folder names, automation scripts, YAML fields, status vocabulary, and code comments may remain English for tool compatibility.

## Core Principles

0. Keep the Obsidian root intentionally small.
   - The only reader-facing first-level entries are `00_Home.md`, `wiki/`, `profile/`, `dashboard/`, and `_system/`.
   - Put all operational logs, automation state, source cards, health reports, templates, navigation backends, archives, and other material that the user does not need to read under `_system/`.
   - Keep `wiki/` limited to finished user-facing knowledge. Its root may contain only `notes/` and `topics/`; logs, plans, scratch files, generated reports, and empty placeholder folders do not belong there.
   - Do not create empty first-level folders. Remove them after their contents are moved or deleted.
   - Repository and runtime files that must remain at the filesystem root for tooling compatibility, including `AGENTS.md`, `README.md`, `LICENSE`, dotfiles, and the `automation/` compatibility entrypoint, are technical exceptions. Hide them from the Obsidian file explorer rather than exposing them as reader-facing navigation.
   - When adding or moving a file, classify it first: knowledge for repeated reading goes to `wiki/`; private user facts go to `profile/`; calculators and trackers go to `dashboard/`; everything operational or agent-facing goes to `_system/`.

1. Source sovereignty belongs to the user.
   - Do not add a new trusted source to `_system/raw/` unless the user explicitly approves it.
   - The agent may suggest sources, but suggestions must stay outside the trusted source registry until approved.
   - The file `_system/raw/source_registry.md` is the source-of-truth for allowed sources.

2. GitHub / workspace boundary is strict.
   - Only operate on repositories under the user's personal GitHub account when the user explicitly asks for GitHub actions.
   - Do not enter, inspect, create, push to, list, or otherwise interact with any GitHub organization, work organization, enterprise workspace, or work-owned repository.
   - If a GitHub command could touch an organization or requires choosing an owner, stop and use only the explicitly named personal account.

3. Raw sources are immutable.
   - Do not edit files under `_system/raw/` after creation except for metadata corrections requested by the user.
   - If a transcript, PDF note, or imported page is incomplete, create a new corrected companion file rather than silently rewriting the original.
   - Clearly label machine-generated summaries and transcripts.

4. The wiki layer is agent-maintained.
   - Files under `wiki/` are synthesized, revised, cross-linked, and maintained by the agent.
   - `wiki/notes/` contains user-facing notes for individual sources: one podcast episode, one YouTube video, one article, or one book.
   - Podcast and YouTube notes must be grouped under a source folder, e.g. `wiki/notes/Example YouTube Channel/{video-note}.md` or `wiki/notes/Example Podcast/{episode-note}.md`.
   - Every book, Podcast, YouTube channel, or recurring video program that has a collection-level overview note must use a same-named source folder. Put the overview/index note inside that folder with the exact name `{source-name}.note.md`, followed by episode, video, part, or chapter notes. Examples: `wiki/notes/财富捷径/财富捷径.note.md` and `wiki/notes/小Lin说/小Lin说.note.md`.
   - Treat the same-named `.note.md` as the source folder index. Keep it at the top of the folder by retaining the exact source/folder name; do not leave collection-level book or program notes in the `wiki/notes/` root.
   - Because dated Podcast/video filenames sort before alphabetic source names in Obsidian core, add every new source folder and its index path to `.obsidian/snippets/source-folder-index-first.css`. Keep the snippet enabled in `.obsidian/appearance.json`; do not add visible `00-` prefixes to index filenames.
   - Keep root-level `AGENTS.md` in place for Codex/project-instruction discovery. It may be hidden from the Obsidian file explorer via `.obsidian/snippets/hide-root-agent-files.css`, but do not move it into `_system/`.
   - `wiki/topics/` contains cross-source topic pages that break information-source boundaries.
   - `_system/source_cards/` contains backend provenance/source cards for Codex, not default user-facing study notes.
   - Wiki pages must cite raw source pages or source registry entries where possible.
   - If two sources disagree, preserve the disagreement instead of forcing a false consensus.
   - The wiki/kiwi layer may grow ahead of the user's learning progress from approved raw sources.
   - Clearly separate agent pre-read synthesis from human-validated learning and personal takeaways.

5. Personal financial data is private and separate.
   - Files under `profile/` and `dashboard/` may contain sensitive personal information.
   - Do not copy private facts into public-style topic pages unless the user explicitly asks.
   - Never infer sensitive facts that the user has not provided.

6. This vault is educational, not professional financial advice.
   - Explain concepts, tradeoffs, assumptions, and risks.
   - Do not present investment actions as guaranteed or universally correct.
   - When giving financial suggestions, tie them to the user's stated profile and assumptions.

## Directory Map

```text
00_Home.md             Human-facing overview: resource progress, knowledge map, current state, and open loops.
wiki/                  User-facing finished knowledge.
wiki/notes/            Source notes and query notes for review. Books and recurring programs use source folders whose same-named `.note.md` file is the folder index.
wiki/topics/           Cross-source topic pages.
dashboard/             User-facing calculators and trackers.
profile/               Private personal financial profile.
_system/               Codex/Obsidian backend files; keep out of the normal user path.
_system/navigation/    Backend navigation files: index and roadmap.
_system/raw/           User-approved raw sources and imported material.
_system/inbox/         Auto-detected or manually dropped candidates awaiting review.
_system/source_cards/  Backend provenance/source cards.
_system/logs/          Operational logs.
_system/health/        Generated health check reports.
_system/templates/     Reusable templates.
_system/automation/    Intake automation plans and scripts.
```

The filesystem root may also contain hidden repository/runtime exceptions required by external tools. These exceptions must not appear as additional reader-facing sections in Obsidian.

## Status Vocabulary

Use these statuses consistently in YAML frontmatter and tables:

- `candidate`: discovered but not approved as a trusted source.
- `approved_source`: approved by the user as a source.
- `inbox`: collected but not yet consumed by the user.
- `queued`: selected by the user for reading/listening/watching.
- `kiwi_ready`: agent has synthesized approved raw material into source cards or topic drafts for later human study.
- `attention_ready`: user activity such as highlights or reading progress exists, but personal reflection is not yet complete.
- `consumed`: the user has read, listened to, or watched it.
- `reflected`: the user has added personal notes or takeaways.
- `ingested`: the agent has integrated it into the wiki layer; this does not imply the user has consumed or reflected on it.
- `archived`: kept for record but not active.

## Required Files

- `_system/raw/source_registry.md`: approved sources and automation permissions.
- `_system/navigation/index.md`: content-oriented catalog of wiki pages.
- `_system/logs/log.md`: chronological append-only activity log.
- `_system/navigation/roadmap.md`: learning roadmap and sequencing rationale.
- `_system/templates/personal_financial_profile.template.md`: template for private financial profile.
- `dashboard/fire_calculator.md`: first-pass financial independence calculator template.
- `_system/automation/intake_plan.md`: RSS/YouTube/podcast intake automation design.

## Source Intake Workflow

When processing a new podcast episode, YouTube video, article, book, or manual note:

1. Check `_system/raw/source_registry.md`.
   - If the source is not approved, place any notes under `_system/inbox/` and ask the user before adding it to `_system/raw/`.
   - For an approved book, reconcile the Weread plugin whitelist with `_system/automation/sync_weread_whitelist.py`. If the title exists on the user's shelf, sync only that book into `_system/inbox/weread/`; if it does not exist, report the missing match and wait for EPUB or another user-provided input.
   - Keep Weread in whitelist mode. A book appearing on the shelf is not source approval, and unapproved Weread exports must never be copied into `_system/raw/` or absorbed into `wiki/`.
2. Create a source folder when appropriate:
   - `_system/raw/podcasts/{source-slug}/{YYYY-MM-DD}-{episode-slug}/`
   - `_system/raw/youtube/{source-slug}/{YYYY-MM-DD}-{video-slug}/`
   - `_system/raw/books/{book-slug}/`
3. Preserve metadata in `source.md`.
4. Save transcript-like material as `transcript.md` only if it is official or clearly labeled.
5. Fetch transcript/captions when available using `_system/automation/fetch_transcript.py`.
6. If no official transcript/caption is available, mark the item as `needs_transcription` before detailed ingestion.
7. Save agent-created source card under `_system/source_cards/` when useful.
8. Create or update a user-facing source note under `wiki/notes/`.
   - Notes are for human review and study.
   - For podcast and YouTube sources, place notes under `wiki/notes/{source-name}/`.
   - For books, Podcasts, YouTube channels, and recurring video programs with an overview note, create `wiki/notes/{source-name}/` and store the overview as `wiki/notes/{source-name}/{source-name}.note.md`. Place chapter, part, episode, and video notes after this folder index.
   - A Podcast/video folder index is an aggregation and navigation page, not approval for the entire creator or feed. Record creator approval separately in `_system/raw/source_registry.md`; never infer it from the existence of the index.
   - Notes should include `TLDR`, `Mindmap`, `Outline & Conclusions`, `Human Reflection`, and `Contributes To Topics`.
   - For podcast and YouTube notes, the `Source` section should include both the original media link and the transcript link when available.
   - `Mindmap` should be an inline Mermaid `mindmap` block for short sources. Number first-level branches in source order using plain labels such as `1 Setup`, `2 Core argument`; avoid `1.` because Obsidian Mermaid may render labels incorrectly. Keep the mindmap source-only and concise. For books, use a high-level map in the book hub and detailed maps in part notes.
   - `TLDR`, `Mindmap`, and `Outline & Conclusions` must describe only the original source. User reflection, personal implications, investment actions, learning status, and Codex interpretation belong only in `Human Reflection`, private profile/dashboard pages, topic synthesis, or backend source cards.
   - `Outline & Conclusions` should be detailed enough that the user can recall the source's structure and main conclusions without replaying the episode or rereading the chapter.
   - Copyright guardrail: source notes and mindmaps should be concise, attributed, paraphrased study aids, not replacements for the original work. Avoid long verbatim excerpts, copied outlines that mirror the source in excessive detail, or public/shareable notes that substitute for watching, listening to, or buying the original source.
   - If `## Human Reflection` is empty, placeholder-only, or explicitly says the user has not yet reflected, add `### Reflective Questions` with exactly five source-specific questions. The questions should help the reader recall the source, identify agreement/disagreement or needed verification, connect the idea to lived experience, consider a possible guardrail/no-action decision, and notice links to existing topics or private profile/dashboard work. These prompts are AI scaffolding, not user reflection, and must not change `reflected` or `learning_status`.
   - Do not add new review questions after the user has already submitted substantial reflection, unless the page is explicitly marked partial or the user asks for more prompts; notes are for post-consumption review.
   - Notes are not raw source truth; cite _system/raw/source cards where possible.
9. Run the mandatory Topic Absorption Workflow after every knowledge-bearing addition or substantive update to a file under `wiki/notes/`. Source material that is sufficient for a note must also be evaluated for integration into `wiki/topics/`; this is not optional and must not depend on a user reminder.
10. Ask the user for or preserve their personal reflection in Home, the relevant `wiki/notes/` page, or a clearly marked human-reflection section.
11. After the user consumes or reflects, update the note, source card, roadmap, and relevant topic pages to mark which parts are human-validated.
12. Topic pages should integrate across source notes using this structure: `Definition`, `Why It Matters`, `Cross-Source Synthesis`, `Source Perspectives`, `Human-Validated Takeaways`, `Needs Verification / Open Questions`, `Related Topics`, `Contributing Notes`.
13. Topic pages should end with `Contributing Notes` linking back to source-level notes where possible.
14. Update `_system/navigation/index.md`.
15. Append a dated entry to `_system/logs/log.md`.

## Topic Absorption Workflow

The topic layer is the integrated knowledge system, not a manually maintained afterthought. Every time the agent adds or substantively updates knowledge in `wiki/notes/`, it must complete this workflow in the same task:

1. Inspect the note's `Contributes To Topics` section and search `_system/navigation/index.md` plus `wiki/topics/` for all relevant existing topic pages.
2. Classify each new note insight as one of:
   - `source_detail`: useful only for recalling this source; keep it in the note.
   - `topic_contribution`: reusable definition, mechanism, comparison, framework, example, qualification, contradiction, or open question; absorb it into one or more topic pages.
   - `human_validated`: a user reflection or takeaway that should update `Human-Validated Takeaways` on the relevant topic pages while preserving its source-note provenance.
   - `private_implication`: personal facts, assumptions, decisions, or calculations; keep these in `profile/` or `dashboard/`, and do not copy them into general topic pages without explicit approval.
3. For every `topic_contribution` or `human_validated` insight:
   - Update the relevant topic's synthesis or source-perspective section.
   - Add the source note under `Contributing Notes` and add the topic under the note's `Contributes To Topics`.
   - Preserve disagreements between sources and label AI synthesis versus human-validated learning.
   - Update the topic's `updated`, `sources`, `status`, and `learning_status` fields when their meaning has changed.
4. Create a new topic page when a reusable concept has no suitable existing home and is sufficiently distinct to support future cross-source synthesis. Do not create a topic merely for a source-specific anecdote or heading.
5. If no topic page is changed, explicitly record `Topic absorption checked: no reusable topic contribution` in the dated log entry for that note update. A note-writing task is incomplete until either relevant topics are updated or this no-update reason is recorded.
6. Update `_system/navigation/index.md` for every new topic and after material topic changes. Append a dated entry to `_system/logs/log.md` naming the notes checked and topics created or updated.
7. Mechanical edits that do not add or change knowledge—formatting, typo fixes, link repairs, metadata-only corrections, or file moves—do not require topic absorption, but must not silently alter meaning.

This workflow applies to source intake, kiwi pre-read, query-note creation, imported highlights, and later human reflection. The agent must run it automatically without asking the user to request topic integration.

## Query Writeback Workflow

When the user asks a personal-finance or knowledge-base question in this project, treat the answer as a possible growth event for the vault.

1. Read `_system/navigation/index.md` first.
2. Read the most relevant pages from `wiki/topics/`, `wiki/notes/`, `profile/`, and `dashboard/` as needed.
3. If needed, inspect raw source files cited by those pages. Do not use raw files to add new trusted sources unless the user has approved the source.
4. Answer the user first, with clear separation between:
   - source-backed claims
   - agent pre-read synthesis
   - human-validated takeaways, if any
   - synthesized interpretation
   - assumptions
   - implications for the user's personal profile
5. Decide whether the answer should be written back:
   - No writeback: one-off clarification, low-reuse explanation, or casual discussion.
   - Topic update: reusable concept, definition, comparison, contradiction, framework, or cross-source synthesis.
   - Query note: a user-specific but reusable analysis, decision memo, checklist, or Q&A worth reviewing later.
   - Profile/dashboard update: user-provided private facts, assumptions, guardrails, decisions, or calculations.
   - Roadmap/Home update: the answer changes the user's next learning action.
6. Writeback rules:
   - Do not write every answer back. Prefer high-signal, reusable, or decision-relevant material.
   - Do not treat an answer as source truth unless it is backed by approved sources or clearly labeled as agent synthesis.
   - Keep private facts in `profile/` or `dashboard/`, not in general topic pages.
   - Ask before storing new sensitive personal facts or changing financial assumptions/actions.
   - For ordinary wiki growth from non-private reusable insights, update the relevant files directly.
   - Link query notes to topic pages, and add the query note under the topic page's `Contributing Notes` when it materially improves that topic.
   - Any query note that adds or changes knowledge must complete the Topic Absorption Workflow in the same task.
   - Update `_system/navigation/index.md` and append a dated entry to `_system/logs/log.md` after meaningful writeback.

## Lint Workflow

Periodically run a wiki health check:

- Missing frontmatter.
- Broken Obsidian links.
- Orphan topic pages.
- Claims without source links.
- Contradictions between sources.
- Stale dashboard assumptions.
- Topics mentioned repeatedly but lacking their own page.
- Inbox items stuck without user reflection.

Write lint results to `_system/logs/log.md` and create specific follow-up tasks in `00_Home.md`, `_system/navigation/roadmap.md`, or `_system/inbox/README.md`.

## Page Conventions

Use Obsidian wikilinks for internal links:

```md
[[应急金]]
[[指数基金]]
```

Prefer concise YAML frontmatter:

```yaml
---
type: topic
title: 应急金
status: draft
updated: 2026-07-08
sources: []
learning_status: ai_draft
tags: [personal-finance]
---
```

For source cards:

```yaml
---
type: source-card
source_type: podcast | youtube | book | article | manual
title:
creator:
status:
consumed: false
reflected: false
ingested: false
learning_status: ai_draft | human_consumed | human_reflected
created: 2026-07-08
sources: []
---
```

## Automation Boundaries

Allowed with user-approved sources:

- Check RSS or channel feeds for updates.
- Create candidate inbox notes.
- Fetch metadata.
- Fetch official transcripts/captions if available.
- Mark items as `needs_transcription` if official transcript/caption is unavailable.
- Create clearly labeled machine summaries.
- Pre-read and synthesize approved raw sources into clearly labeled `ai_synthesis` / `kiwi_ready` wiki drafts.
- Remind the user to consume and reflect.

Not allowed without explicit user approval:

- Adding a new source to the trusted registry.
- Treating a machine summary as raw source truth.
- Marking an item as consumed or reflected on behalf of the user.
- Treating agent synthesis as human learning or personal conviction.
- Making investment decisions.
- Moving private profile facts into general topic pages.

## Financial Profile Rules

The profile should capture:

- Goals.
- Time horizon.
- Location and tax context if the user chooses to provide it.
- Income, expenses, assets, liabilities, and savings rate.
- Risk tolerance.
- Existing accounts and constraints.
- Behavioral tendencies and learning preferences.

The agent may calculate from provided numbers but must not invent missing figures.
