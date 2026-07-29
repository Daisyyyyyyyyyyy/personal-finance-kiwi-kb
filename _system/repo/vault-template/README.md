# Personal Finance Kiwi KB Vault Template

## Language / 语言

- [中文](#中文)
- [English](#english)

## 中文

这是一个可复制的 Obsidian vault template，用来建立本地优先、AI 可维护、用户亲自学习的个人理财知识库。

## 使用方式

1. 用 Obsidian 打开这个 `_system/repo/vault-template/` folder，或把它复制成一个新的 vault folder。
2. 让 Codex 或其他 agent 使用 repo 中的 `_system/repo/skill/SKILL.md` 引导初始化。
3. 初始化时填写：
   - 你信任的 YouTube channels。
   - 你信任的 podcast RSS feeds。
   - 你准备导入的书籍。
   - 更新频率。
   - transcript 获取方式：official captions first、本地 Whisper fallback、或 API fallback。
   - 如果选择本地 Whisper，是否安装 vault-local media tools 并下载默认推荐的 `ggml-small.bin`。
4. 初始化完成后，从 `00_Home.md` 开始使用。

选择本地 Whisper 后，setup 会安装本地 `yt-dlp`、ffmpeg、OpenCC 并下载 model；随后可在本机转录 podcast/video，不需要 ASR API 调用费用。这些依赖、模型和音频都应留在本地，不提交到 GitHub。

如果使用 Codex scheduled task 运行 daily intake，请 trust 这个 vault project，并在初始化后完整退出、重新打开一次 Codex。模板内的 `.codex/rules/personal-finance-kb.rules` 会精确放行 daily intake entrypoint；否则 `workspace-write` 会默认禁止 shell command 出网。

## 原则

- 用户决定哪些 source 可信。
- AI 可以预读和整理，但不能把预读当成用户已学习。
- raw/source material 保留在本地，不应公开发布。
- `wiki/notes` 给人回看单个 source。
- `wiki/topics` 跨 source 整合概念。
- `profile/` 和 `dashboard/` 用于私人或 sample 财务假设。

本模板包含一个精简、转述的《穷查理宝典》AI 预读 demo，用来展示 note → Topic Absorption；它不包含 EPUB、原文、私人 reflection、音频、视频或完整 transcript。

## English

This is a copyable Obsidian vault template for building a local-first personal finance knowledge base maintained by an AI agent.

## How to use

1. Open this `_system/repo/vault-template/` folder in Obsidian, or copy it into a new vault folder.
2. Ask Codex or another agent to use `_system/repo/skill/SKILL.md` from the repo.
3. During setup, provide:
   - trusted YouTube channels
   - trusted podcast RSS feeds
   - books you plan to add
   - update cadence
   - transcript mode: official captions first, local Whisper fallback, or API fallback
   - whether to install vault-local media tools and download the recommended `ggml-small.bin` model
4. Start from `00_Home.md`.

With local Whisper, setup installs local yt-dlp, ffmpeg, and OpenCC, then downloads the model. Podcast/video transcription can run locally without ASR API fees. Keep dependencies, models, and audio out of GitHub.

For Codex scheduled intake, trust this vault project and fully restart Codex once after setup. The included `.codex/rules/personal-finance-kb.rules` allows only the daily intake entrypoint to cross the outbound-network restriction that `workspace-write` applies to shell commands.

## Principles

- The user decides which sources are trusted.
- AI may pre-read and organize, but must not mark AI synthesis as human learning.
- Raw/source material stays local and should not be published.
- `wiki/notes` reviews individual sources.
- `wiki/topics` integrates across sources.
- `profile/` and `dashboard/` store private or sample financial assumptions.

This template includes a concise, paraphrased `Poor Charlie's Almanack` AI pre-read demo showing note-to-topic absorption. It includes no EPUB, source text, private reflection, audio, video, or full transcript.
