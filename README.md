# Personal Finance Kiwi KB

Build a local-first, AI-maintained personal finance knowledge base from sources you trust.

用你信任的信息源，搭建一个本地优先、可由 AI agent 维护的个人理财知识库。

## Choose Your Language / 选择语言

- [中文说明](_system/repo/docs/README.zh-CN.md)
- [English README](_system/repo/docs/README.en.md)

## What This Repo Contains / 这个 repo 包含什么

```text
_system/repo/skill/            Agent skill instructions for Codex / Claude-style agents
_system/repo/references/       Detailed rules for source policy, transcripts, privacy, and structure
_system/repo/vault-template/   Clean Obsidian starter vault
_system/repo/scripts/          Guided setup, local media/model installers, and release checks
```

## Quick Start / 快速开始

```bash
git clone https://github.com/Daisyyyyyyyyyyy/personal-finance-kiwi-kb.git
cd personal-finance-kiwi-kb
python3 _system/repo/scripts/init_personal_finance_kb.py --vault _system/repo/vault-template --force
```

If you choose local Whisper, setup offers to install vault-local `yt-dlp`, ffmpeg, OpenCC, and the recommended `ggml-small.bin` model. Podcast/video transcription can then run locally without ASR API fees.

The starter vault includes a concise, paraphrased `《穷查理宝典》` demo showing how one source note grows four topic pages. It does not include the EPUB or any private reflection.

Then open `_system/repo/vault-template/` in Obsidian, or copy it into a new vault folder, and ask your agent:

```text
Use the personal-finance-kiwi-kb skill to initialize my personal finance vault.
```

For Codex scheduled intake, trust the vault project and fully restart Codex once
after setup. The included `.codex/rules/personal-finance-kb.rules` grants the
daily intake entrypoint the outbound network access that `workspace-write`
scheduled tasks otherwise block.
