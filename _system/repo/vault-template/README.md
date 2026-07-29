# Personal Finance Kiwi KB Vault Template

## Language / 语言

- [中文](#中文)
- [English](#english)

## 中文

这是一个只读、可复制的 Obsidian vault template，用来建立本地优先、AI 可维护、用户亲自学习的个人理财知识库。

## 使用方式

不要直接打开或修改公开 repo 里的这个 folder。它只是 bootstrap 的安装输入，真实 vault 必须创建在 repo 外。

1. 用户本人安装并登录 [ChatGPT desktop with Codex](https://chatgpt.com/download/) 和 [Obsidian](https://obsidian.md/download/)。
2. 把这句话发给 Codex：`请安装并使用 Daisyyyyyyyyyyy/personal-finance-kiwi-kb，自动搭建并配置我的个人理财知识库。`
3. Codex 读取 repo 中的 `_system/repo/skill/SKILL.md`，把模板复制到 repo 外的新 vault。
4. 初始化时填写：
   - 你信任的 YouTube channels。
   - 你信任的 podcast RSS feeds。
   - 你准备导入的书籍。
   - 更新频率。
   - transcript 获取方式：official captions first、本地 Whisper fallback、或 API fallback。
   - 如果选择本地 Whisper，是否安装 vault-local media tools 并下载默认推荐的 `ggml-small.bin`。
5. Codex 创建 daily automation 并运行 doctor；只有 `status: ready` 才算完成。
6. 用户用 Obsidian 打开新建的外部 vault，从 `00_Home.md` 开始使用。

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

This is an immutable, copyable Obsidian vault template for building a local-first personal finance knowledge base maintained by an AI agent.

## How to use

Do not open or personalize this folder inside the public repo. It is bootstrap input; the live vault must be created outside the repo.

1. The user installs and signs in to [ChatGPT desktop with Codex](https://chatgpt.com/download/) and [Obsidian](https://obsidian.md/download/).
2. Send Codex: `Please install and use Daisyyyyyyyyyyy/personal-finance-kiwi-kb to automatically build and configure my personal finance knowledge base.`
3. Codex reads `_system/repo/skill/SKILL.md` and copies this template to a new external vault.
4. During setup, provide:
   - trusted YouTube channels
   - trusted podcast RSS feeds
   - books you plan to add
   - update cadence
   - transcript mode: official captions first, local Whisper fallback, or API fallback
   - whether to install vault-local media tools and download the recommended `ggml-small.bin` model
5. Codex creates the daily automation and runs doctor; setup is complete only at `status: ready`.
6. Open the new external vault in Obsidian and start from `00_Home.md`.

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
