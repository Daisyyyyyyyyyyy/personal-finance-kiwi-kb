# Personal Finance Kiwi KB

A local-first, Obsidian-friendly personal finance knowledge base template maintained by an AI agent.

You choose trusted sources, actually read/listen/watch them, and write reflection. Codex, Claude, or another agent handles intake, transcription, pre-reading, synthesis, cross-linking, health checks, and reminders. The goal is not to outsource learning to AI. The goal is to build a self-growing learning system that stays local, traceable, and reviewable.

This project is for starting from "I know I should learn personal finance, but the material is too scattered and I don't know how to keep going" and gradually turning podcasts, YouTube videos, books, reflections, and personal assumptions into a local knowledge base.

## Who is this for?

This is for people who:

- Want to learn personal finance systematically without drowning in fragmented content.
- Want podcasts, YouTube videos, books, and personal notes in one knowledge base.
- Want AI to prepare and organize knowledge ahead of time without pretending the user has learned it.
- Want personal financial data stored locally.
- Want to turn an Obsidian vault into a long-term learning system.
- Want Codex, Claude, or another agent to help maintain the vault without letting the agent choose sources or make financial decisions.

This is not a professional investing dashboard and not financial advice. It is closer to a personal finance learning operating system: it tracks sources, progress, reflection, concept links, and personal assumptions.

## What it builds

```text
approved sources
-> feed check / manual import
-> raw transcript or book notes
-> AI pre-read synthesis
-> wiki notes
-> cross-source topic pages
-> human consumption and reflection
-> profile/dashboard updates when relevant
```

Core layers:

- `wiki/notes/`: source-level notes for one podcast episode, YouTube video, book, or reusable query note.
- `wiki/topics/`: cross-source topic pages that break source boundaries and integrate views on the same concept.
- `profile/`: personal financial profile; private by default. The template only ships a sample profile.
- `dashboard/`: FIRE calculator, financial ratios, and investing guardrails.
- `_system/`: backend area for raw sources, inbox, templates, source cards, logs, and automation.

After setup, you get a clean Obsidian vault skeleton, a source registry, sample profile/dashboard pages, and a workflow that an agent can continue maintaining. The starter vault also contains a concise, paraphrased `Poor Charlie's Almanack` demo showing one source note absorbed into four topics; it ships no EPUB or private reflection.

## How is this different from normal notes or RAG?

Normal notes often grow into a pile of saved material where it is unclear what you have actually learned, what AI only pre-read, and what has become part of your own thinking. This project separates status explicitly:

- `Codex Prepared`: AI has processed or pre-read the material.
- `Human Consumed`: the user has read/listened/watched.
- `Human Reflected`: the user has written reflection.
- `kiwi_ready`: AI has synthesized material that can enter wiki/topics.

That means AI can grow the knowledge base ahead of the user, but it cannot pretend "AI read it" means "you learned it."

## One-sentence start

First, the user installs and signs in to these apps from their official sites:

- [ChatGPT desktop with Codex](https://chatgpt.com/download/)
- [Obsidian](https://obsidian.md/download)

Then send this one sentence to Codex:

```text
Please install and use Daisyyyyyyyyyyy/personal-finance-kiwi-kb to automatically build and configure my personal finance knowledge base.
```

Codex clones the repo, reads the skill, creates the real vault outside the repo, collects local configuration, installs user-approved dependencies, creates the daily automation, and runs doctor. The user only confirms the apps, vault location, trusted sources, transcript mode, and schedule.

`_system/repo/vault-template/` is immutable public installer input. Never use it as the live vault or write personal configuration into it.

## Manual fallback

```bash
git clone https://github.com/Daisyyyyyyyyyyy/personal-finance-kiwi-kb.git
cd personal-finance-kiwi-kb
python3 _system/repo/scripts/bootstrap_personal_finance_kb.py \
  --vault "$HOME/Documents/Personal Finance Knowledge Base"
```

Bootstrap asks:

- Which YouTube channels should be trusted sources?
- Which podcast RSS feeds should be trusted sources?
- Which books do you plan to add?
- How often should feeds be checked?
- Should transcripts use local Whisper, API fallback, or metadata only?
- Which lightweight local model should be used?

If you choose `local_whisper`, setup offers to install vault-local `yt-dlp`, ffmpeg, and OpenCC, then download the recommended `ggml-small.bin` model. Podcast/video download, conversion, and transcription can then run locally without ASR API fees. These dependencies and model files stay local and should not be committed.

Bootstrap copies reusable automation scripts, media/model installers, doctor, and templates into the external target vault. Setup is complete only after doctor reports `status: ready` and an active daily automation receipt is present.

## Use it as an agent skill

Point your agent to:

```text
_system/repo/skill/SKILL.md
```

Then use the one-sentence prompt above.

## What does bootstrap collect?

Bootstrap does not choose sources for the user. It writes the user's already-trusted sources into local configuration. It collects:

- YouTube channel display name and channel URL / RSS feed URL.
- Podcast display name and RSS feed URL.
- Planned books, authors, and status.
- Feed update cadence, defaulting to every 24 hours.
- Transcript policy:
  - `local_whisper`: privacy-first, recommended for long podcast/video content.
  - `api_fallback`: official transcript first, then API ASR only with user approval.
  - `metadata_only`: collect metadata but do not auto-transcribe.
- Local Whisper model preference:
  - `ggml-base.bin`: lighter.
  - `ggml-small.bin`: recommended default balance.
  - `ggml-medium.bin`: slower, better quality.

## Recommended trigger

```text
Please install and use Daisyyyyyyyyyyy/personal-finance-kiwi-kb to automatically build and configure my personal finance knowledge base.
```

## Design philosophy

### Build the learning system first

Do not dump books, videos, and podcasts into AI all at once. First define the learning system: which sources are trusted, what has been processed, what the human has consumed, and what has been reflected on.

### AI can pre-read, but it cannot internalize for you

The kiwi/wiki layer may grow ahead of the user's learning progress. AI can synthesize sources, create topic pages, and connect concepts. But `consumed` and `reflected` belong only to real human learning activity.

### Separate human-facing knowledge from machine-facing backend

`wiki/` is for finished human-facing knowledge. `_system/` is for agent and automation backend files. Raw sources, source cards, logs, and automation state should not clutter the normal user path.

### Privacy and copyright first

Real financial profiles, EPUB/PDF files, audio/video, full transcripts, local model files, and API keys should never be published in a public repo. This template ships structure, sample files, and workflow rules only.

## Transcript policy

Recommended default:

1. Use official captions/transcripts when available.
2. Use local Whisper fallback for long podcast/video content.
3. Use API ASR only when the user explicitly accepts sending audio chunks to a third party.

This repo does not ship model binaries. Suggested starting points:

- `ggml-small.bin`: recommended balance between speed and quality.
- `ggml-base.bin`: lighter for weaker machines.
- `ggml-medium.bin`: slower, better quality.

You can also run the installer directly:

```bash
python3 _system/repo/scripts/install_media_tools.py --vault "/path/to/your/external/vault"
python3 _system/repo/scripts/install_whisper_model.py --vault "/path/to/your/external/vault" --model ggml-small.bin
```

`--vault` must point to a real vault outside the public repository.

## Maintenance cadence

### WeRead highlights

The WeRead bookshelf is not the trusted source list. Only books explicitly approved in `_system/raw/source_registry.md` may sync highlights into the raw/wiki pipeline.

```bash
python3 _system/automation/sync_weread_whitelist.py --write
```

This command keeps the plugin in whitelist mode, matches approved titles against the local WeRead catalog, and adds matching `bookId` values to the whitelist. If a title is not found locally, confirm it through the plugin's bookshelf selector; if it is not on the shelf, wait for an EPUB or another user-provided source. Historical exports for unapproved books may remain under `_system/inbox/weread/`, but daily intake ignores them and never copies them into raw or wiki.

Recommended default cadence:

- Daily intake: check approved RSS / YouTube / Bilibili feeds every 24 hours.
- Weekly health check: check broken links, orphan topics, stale inbox items, and dashboard open assumptions.
- Weekly growth review: choose only 1-2 high-leverage learning tasks instead of pushing everything to the user.
- Monthly dashboard review: update private profile/dashboard assumptions only with user approval.

The 24h runner should be local, not GitHub-dependent. Recommended approaches:

- macOS: create a daily `launchd` job.
- Linux: use `cron` or a systemd timer.
- Codex or another agent with recurring automation support: schedule the same intake command as a recurring automation.

The complete daily growth loop is:

```text
discover update
-> fetch official transcript or run local Whisper
-> return a persistent transcript-ready queue where ingested=false
-> create/update the grouped wiki note
-> complete Topic Absorption in the same task
-> update topics / index / Home / log
-> set ingested=true only after all writes succeed
```

`consumed/reflected` never changes automatically. If knowledge-layer writeback fails, the inbox item stays `ingested: false` and is retried on a later run.

### Network permission for Codex scheduled tasks

Under `workspace-write`, Codex scheduled tasks block outbound network access for shell commands by default. This repo includes `.codex/rules/personal-finance-kb.rules`, which allows only these daily-intake entrypoints to run outside the sandbox; it does not allow arbitrary Python commands:

```text
python3 automation/daily_intake.py
python3 _system/automation/daily_intake.py
```

After cloning or initializing a vault:

1. Trust the project in Codex.
2. Confirm that `.codex/rules/personal-finance-kb.rules` exists; bootstrap copies it automatically.
3. Fully quit and reopen Codex so the new rule is loaded.
4. Make the scheduled task use one of the exact commands above.

The scheduled-task prompt should also say to run the command outside the network-disabled sandbox and, on the sandbox `execution_error`, retry once with approved elevated execution. This prevents the agent from treating the first restricted attempt as a successful intake.

The task must also process `knowledge_growth_candidates` from the runner's JSON according to `AGENTS.md`. Merely running the Python command without completing note, Topic Absorption, index, Home, and log writeback is not a complete daily intake.

Validate the rule without accessing the network or changing the vault:

```bash
codex execpolicy check --pretty \
  --rules .codex/rules/personal-finance-kb.rules \
  -- python3 automation/daily_intake.py
```

If the rule is not active, the runner now returns an actionable `execution_error` before writing state or logs instead of presenting the Codex sandbox restriction as an ordinary feed outage.

To check feeds and WeRead without starting long transcription jobs:

```bash
cd "/path/to/your/vault"
python3 _system/automation/daily_intake.py --force --skip-transcripts
```

`--force` bypasses the short feed cache and checks live sources directly; scheduled runs may still use the short cache to reduce Bilibili risk-control pressure.

Bilibili sources use the official legacy space API first to avoid triggering WBI risk control up front; the signed WBI API is kept as fallback. If anonymous requests trigger `412` / `-799` / `-352` risk control, the runner can use a configured same-creator YouTube Atom feed. If both are temporarily unavailable, it may reuse a cache no older than seven days. Source statuses are explicit:

- `live_bilibili_legacy` / `live_bilibili_wbi` / `live_podcast` / `live_youtube`: live fetch succeeded.
- `live_youtube_fallback`: Bilibili failed and the same creator's YouTube feed succeeded live.
- `cache_fresh` / `cache_stale`: an old list was reused and cannot reveal newer posts.
- `network_unavailable_podcast` / `network_unavailable_youtube` / `network_unavailable_bilibili`: DNS or outbound network access was unavailable, so the update check was explicitly deferred; this is not a source configuration error.

If the local network is temporarily unavailable, daily intake records the problem as `defer` and continues with offline-safe steps. If it detects that macOS Codex Seatbelt explicitly blocks outbound networking, the runner returns a nonzero status and an actionable `execution_error` before changing state. Real configuration, parsing, or API-shape errors still print `fail` and return a nonzero status.

Users with persistent Bilibili risk control may set a full browser cookie in the local scheduler environment: `BILIBILI_COOKIE="SESSDATA=...; bili_jct=...; DedeUserID=..."`. `BILIBILI_SESSDATA` alone is still supported, but the full cookie is more stable. Cookies must never be committed.

## Codex completion contract

The skill currently lives at:

```text
_system/repo/skill/SKILL.md
```

Codex must treat the repo and template as immutable installer input, create the real vault outside the repo, and complete all of the following:

1. Write source and transcript configuration that stays local.
2. Create and confirm the local daily automation.
3. Write an active automation receipt.
4. Run `python3 _system/automation/doctor.py --vault <vault-path> --require-automation`.

Codex must not claim completion unless doctor reports `status: ready`.

## Skill structure

```text
personal-finance-kiwi-kb/
├── _system/repo/skill/
│   └── SKILL.md
├── _system/repo/references/
│   ├── source-policy.md
│   ├── transcript-workflow.md
│   ├── privacy-and-copyright.md
│   └── vault-structure.md
├── _system/repo/vault-template/
│   ├── 00_Home.md
│   ├── wiki/
│   ├── dashboard/
│   ├── profile/
│   └── _system/
└── _system/repo/scripts/
    ├── bootstrap_personal_finance_kb.py
    ├── init_personal_finance_kb.py
    ├── doctor.py
    ├── install_media_tools.py
    ├── install_whisper_model.py
    ├── check_template_links.py
    └── check_public_release.py
```

## What this repo does not include

To protect privacy and copyright, this repo does not include:

- Real personal financial profile data.
- EPUB/PDF books.
- Downloaded audio/video.
- Full transcripts.
- Local Whisper model binaries.
- `.env` or API keys.
- Private Obsidian workspace state.
- Your active `_system/raw/source_registry.md`; the repo only ships a blank example/template.

## Language convention

User-facing Chinese content defaults to Simplified Chinese. Technical and finance terms may stay in English when translation would be awkward or less precise: Codex, Obsidian, wiki, kiwi, raw, source, topic, note, dashboard, profile, FIRE, ETF, DCA, API, prompt, workflow, status.

## License

Code, templates, and skill instructions are released under the MIT License. Educational sample content is for demonstration only and is not financial advice.
