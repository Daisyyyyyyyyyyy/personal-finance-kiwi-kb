# Personal Finance Kiwi KB

Build a local-first, AI-maintained Obsidian personal finance knowledge base
from sources you approve.

用一句话，让 Codex 引导你建立一个本地优先、隐私优先、会持续生长的个人理财知识库。

## One-Sentence Start / 一句话启动

Send this to Codex:

```text
请安装并使用 Daisyyyyyyyyyyy/personal-finance-kiwi-kb，自动搭建并配置我的个人理财知识库。
```

Codex should handle the technical setup. You only confirm required desktop
apps, choose the vault location, approve sources, choose transcript mode, and
choose the daily intake cadence.

## Prerequisites / 准备工作

Install these yourself from the official sites before bootstrap:

- [ChatGPT desktop with Codex](https://chatgpt.com/download/)
- [Obsidian](https://obsidian.md/download)

The bootstrap pauses if either app is not confirmed. It never installs GUI
applications silently.

## What Codex Must Do

1. Read [`_system/repo/skill/SKILL.md`](_system/repo/skill/SKILL.md).
2. Create the real vault outside this cloned repository.
3. Copy the immutable starter template.
4. Collect only user-approved sources and local preferences.
5. Install approved local transcript dependencies.
6. Create and confirm the daily local automation.
7. Run `doctor.py --require-automation`.
8. Report completion only when doctor passes.

Personal sources, profiles, raw files, transcripts, models, and automation
state must never be written into this public repository.

## Manual Bootstrap

```bash
git clone https://github.com/Daisyyyyyyyyyyy/personal-finance-kiwi-kb.git
cd personal-finance-kiwi-kb
python3 _system/repo/scripts/bootstrap_personal_finance_kb.py \
  --vault "$HOME/Documents/Personal Finance Knowledge Base"
```

Do not run setup against `_system/repo/vault-template/`. That directory is
public, immutable input.

For non-interactive setup:

```bash
python3 _system/repo/scripts/bootstrap_personal_finance_kb.py \
  --vault "$HOME/Documents/Personal Finance Knowledge Base" \
  --config _system/repo/config/setup.example.json \
  --non-interactive
```

## Included

```text
_system/repo/skill/            Codex operating instructions
_system/repo/vault-template/   Immutable Obsidian starter template
_system/repo/scripts/          Bootstrap, installers, doctor, and release checks
_system/repo/config/           Non-interactive setup example
```

The starter includes a concise, paraphrased `《穷查理宝典》` demo showing how
one source note grows topic pages. It contains no EPUB or private reflection.

## Language / 语言

- [中文说明](_system/repo/docs/README.zh-CN.md)
- [English README](_system/repo/docs/README.en.md)
