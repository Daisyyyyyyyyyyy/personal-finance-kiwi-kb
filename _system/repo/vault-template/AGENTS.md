# Personal Finance Kiwi KB Agent Rules

This vault is a local-first, Obsidian-compatible personal finance knowledge base inspired by Karpathy's llm-wiki pattern.

## First-Run Completion

- This folder must be an external copied vault, not the public repo's bundled `vault-template`.
- Confirm ChatGPT desktop with Codex and Obsidian are installed by the user.
- Do not report setup complete until the daily automation is confirmed active,
  `_system/automation/automation_receipt.json` exists, and
  `_system/automation/doctor.py --require-automation` returns `status: ready`.

## Core Rules

- Main reader-facing language is Simplified Chinese; keep established technical terms in English when clearer.
- The human owns source selection, financial decisions, and learning.
- The agent may pre-read and synthesize approved raw sources, but must not mark user learning as consumed or reflected.
- Do not add a new trusted source unless the user explicitly approves it.
- Raw sources under `_system/raw/` are local and should not be published.
- `wiki/notes/` contains source-level notes for human review.
- `wiki/topics/` contains cross-source topic pages.
- Private financial data belongs in `profile/` and `dashboard/`, not general topic pages.
- This vault is educational and not professional financial advice.

## Source Intake Workflow

1. Check `_system/raw/source_registry.md`.
2. Create or update an inbox note under `_system/inbox/`.
3. Fetch official transcripts/captions first.
4. If unavailable and approved, use local Whisper fallback or an explicitly approved API fallback.
5. Create a source card only when useful for provenance.
6. Create or update a grouped user-facing note under `wiki/notes/{source-name}/`.
7. Run Topic Absorption in the same task; it is mandatory for every knowledge-bearing note addition or update.
8. Update `_system/navigation/index.md`, `00_Home.md`, and append `_system/logs/log.md`.
9. Only after all required writes succeed, mark the inbox item `ingested: true`; never change `consumed` or `reflected`.
10. Ask for or preserve human reflection separately.

## Topic Absorption

For every knowledge-bearing source note:

1. Read its `Contributes To Topics` section and inspect existing `wiki/topics/`.
2. Keep source-only recall details in the note.
3. Absorb reusable definitions, mechanisms, comparisons, frameworks, qualifications, contradictions, and open questions into relevant topic pages.
4. Create a topic only when the concept is reusable and distinct.
5. Link the note and topics both ways through `Contributes To Topics` and `Contributing Notes`.
6. Keep AI synthesis separate from `Human-Validated Takeaways`; never invent user agreement or reflection.
7. Preserve disagreements rather than forcing consensus.
8. If no topic changes, record `Topic absorption checked: no reusable topic contribution` in the dated log entry.

## Source Note Structure

Podcast, YouTube, article, and book notes should include:

- `TLDR`
- source-only Mermaid `Mindmap`
- detailed but concise `Outline & Conclusions`
- `Source`
- `Human Reflection`
- exactly five source-specific `Reflective Questions` while Human Reflection is empty
- `Contributes To Topics`

## Query Writeback

When the user asks a reusable finance question, answer first, then decide whether to write back to:

- `wiki/topics/` for reusable concepts.
- `wiki/notes/` for query notes or decision memos.
- `profile/` or `dashboard/` for private assumptions or calculations.
- For books, `_system/raw/source_registry.md` is the approval gate. Keep the Weread plugin in whitelist mode, match newly approved titles against the user's shelf, and sync highlights only for approved matches into `_system/inbox/weread/`.
- `00_Home.md` for next actions.
