# Personal Finance Kiwi KB Bootstrap Rules

This repository is an installer and public template. It is not the user's live
Obsidian vault.

## Mandatory First Run

When the user asks to build, initialize, install, or configure a Personal
Finance KB:

1. Read `_system/repo/skill/SKILL.md`.
2. Confirm the user has installed and signed in to the ChatGPT desktop app
   with Codex access, and has installed Obsidian. If either is missing, provide
   only the official download links and pause:
   - `https://chatgpt.com/download/`
   - `https://obsidian.md/download`
3. Never write personal sources, profile data, automation state, or raw
   material into this repository or `_system/repo/vault-template/`.
4. Ask only for choices the user must own:
   - target vault path
   - approved YouTube, Podcast, Bilibili, and book sources
   - transcript mode, default `local_whisper`
   - daily check time or cadence
5. Write those answers and prerequisite confirmations to a temporary JSON
   config outside this repository.
6. Run `_system/repo/scripts/bootstrap_personal_finance_kb.py` with an external
   vault path and that config.
7. Create the local daily automation as required by the skill. Never mark
   `consumed` or `reflected`.
8. Write `_system/automation/automation_receipt.json` only after the scheduler
   or Codex automation is confirmed active.
9. Run `_system/automation/doctor.py --require-automation` from the created
   vault. Do not report completion until it passes, or clearly report the exact
   user action still blocking completion.

## Safety

- The bundled template is immutable input. Copy it; do not personalize it.
- The target vault must be outside this Git repository.
- Source approval belongs to the user.
- Keep EPUBs, PDFs, audio, video, transcripts, models, API keys, personal
  profiles, and active source registries out of the public repository.
- Use official transcripts first and local Whisper as the default fallback.
- Treat the system as educational, not professional financial advice.

## Repository Work

Only modify this repository when the user explicitly asks to develop or publish
the project itself. For ordinary knowledge-base setup, all user-owned writes go
to the external target vault.
