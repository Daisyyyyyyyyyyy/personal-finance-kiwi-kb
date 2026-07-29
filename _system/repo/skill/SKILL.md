---
name: personal-finance-kiwi-kb
description: "Create, initialize, and maintain a local-first Obsidian personal finance knowledge base inspired by Karpathy's llm-wiki/kiwi pattern. Use when the user wants to build a self-growing finance KB, collect trusted YouTube/podcast/book sources, generate source notes and topic pages, run transcript intake with local Whisper or API ASR, maintain learning progress, or package the vault for sharing."
---

# Personal Finance Kiwi KB

Use this skill to help a user create and operate a local-first personal finance knowledge base in Obsidian. The human owns source selection, learning, reflection, and financial decisions. The agent may collect approved sources, transcribe, pre-read, synthesize, cross-link, and maintain the wiki layer.

## First-Run Welcome

When first triggered, explain briefly:

> I will handle the technical setup. You only need to confirm the required apps, choose where the vault lives, approve sources, choose transcript mode, and choose the daily check cadence.

First confirm that the user has installed and signed in to:

- ChatGPT desktop with Codex: `https://chatgpt.com/download/`
- Obsidian: `https://obsidian.md/download`

The user downloads GUI apps themselves. If either is missing, provide the
official link and pause before creating the vault.

## Mandatory Bootstrap Workflow

1. Treat the cloned repository and `_system/repo/vault-template/` as immutable
   public installer files, never as the user's live vault.
2. Ask for:
   - an external target vault path
   - approved YouTube, Podcast, Bilibili, and book sources
   - transcript mode, default `local_whisper`
   - daily cadence or preferred local run time
3. Write the answers to a temporary JSON file outside the repository using the
   shape in `_system/repo/config/setup.example.json`. Set both prerequisite
   confirmations to `true` only after the user confirms them.
4. Run:

```bash
python3 _system/repo/scripts/bootstrap_personal_finance_kb.py \
  --vault <external-vault-path> \
  --config <temporary-setup-json> \
  --non-interactive
```

5. Create the local daily automation before reporting completion.
6. Write the automation receipt only after the automation is confirmed active.
7. Run doctor with `--require-automation`.
8. Continue fixing technical failures until doctor passes. Stop only for a
   required user permission, app install, source approval, or unavailable
   platform capability.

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
- Use Codex `automation_update` when available. Otherwise configure `launchd`,
  cron, or a systemd timer and clearly identify the fallback.
- Verify `.codex/rules/personal-finance-kb.rules`, ask the user to trust the
  external vault project, and restart ChatGPT desktop once so the rule loads.
- The scheduled prompt must run `python3 automation/daily_intake.py` outside
  the network-disabled sandbox, process `knowledge_growth_candidates`, complete
  Topic Absorption, update index/Home/log, and preserve `consumed/reflected`.
- After confirming the automation is active, write:

```json
{
  "status": "ACTIVE",
  "runner": "python3 automation/daily_intake.py",
  "managed_by": "codex_automation",
  "consumed_reflected_unchanged": true
}
```

to `_system/automation/automation_receipt.json`.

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

## Completion Contract

Run:

```bash
python3 _system/automation/doctor.py --vault <vault-path> --require-automation
```

Report "setup complete" only when it returns `status: ready`. A completed setup
has an external vault, private local config, required tools for the selected
transcript mode, an active daily automation receipt, and a successful intake
dry-run.

Canonical trigger:

```text
请安装并使用 Daisyyyyyyyyyyy/personal-finance-kiwi-kb，自动搭建并配置我的个人理财知识库。
```
