---
type: home
title: 个人理财知识库总览
updated: 2026-07-29
---

# 个人理财知识库总览

这里是你的个人理财知识库入口。它应该回答三个问题：Codex 已经准备了什么、你已经学习到哪里、下一步该做什么。

## 第一次使用

- [ ] 确认 bootstrap 已完成，并添加你信任的 YouTube channels、podcast RSS feeds 和书籍。
- [ ] 确认 source registry：`_system/raw/source_registry.md`。
- [ ] 选择 update cadence，默认每天检查一次。
- [ ] 选择 transcript 方式：official captions first，本地 Whisper fallback。
- [ ] 选择本地 Whisper 时，安装 vault-local `yt-dlp`、ffmpeg、OpenCC 和 Whisper model。
- [ ] 填写或复制 sample profile：`profile/personal_financial_profile.md`。

## 这个知识库如何使用

- `Resources` 是你批准过的 podcast、YouTube 频道、书籍和自己的学习记录。Codex 不能擅自新增 trusted source。
- `wiki/notes` 是单个 source 的学习笔记：一集 podcast、一个视频或一本书都会有自己的 note。
- `wiki/topics` 是跨 source 的主题页：它把不同 notes 里的观点整合成可复用知识。
- 所有资源统一使用三个进度阶段：`AI 已预读` 表示 wiki 已准备好；`用户已读` 表示你已亲自阅读、观看或收听；`用户已反思` 表示你已提交自己的理解与判断。
- 私人财务假设放在 `profile/` 和 `dashboard/`，不会混进公开风格的 topic pages。

## 学习资源

### Podcast & YouTube

| 来源 | AI 已预读 | 用户已读 | 用户已反思 | 继续 |
|---|---:|---:|---:|---|
| 待添加 | - | - | - | 请 Codex 更新 approved sources |

### 书籍

| 资源 | AI 已预读 | 用户已读 | 用户已反思 | 继续 |
|---|---:|---:|---:|---|
| [[穷查理宝典.note]]（公开示例） | 是 | 否 | 否 | 查看 note 与 4 个已吸收 topics |
| 你的书籍 | - | - | - | 添加自己合法取得的 EPUB 或 WeRead highlights |

## 知识地图

初始化后，Codex 会在这里维护你的 topic map。

状态只使用三个 preset，并显示每个 topic 当前达到的最高阶段：`AI 已预读` → `用户已读` → `✅`。其中 `✅` 表示用户已经反思并完成当前阶段的知识内化；topic 仍可随新 source 继续更新。

### 理财基础

- [[应急金]]
- [[储蓄率]]
- [[复利]]
- [[财务自由]]

### 投资基础

- [[指数基金]]
- [[基金定投]]
- [[资产配置]]
- [[回撤]]

### 决策质量与投资行为

- [[投资者行为]]
- [[能力圈]]
- [[多元思维模型]]
- [[机会成本]]

## 当前状态

- 还没有已批准的可信 source。
- 还没有用户亲自学习过的 source。
- 内置《穷查理宝典》AI 预读示例只用于演示 note → topics 的生长流程，不代表 source approval，也不包含 EPUB。
- 示例 dashboard 可以用来理解系统如何工作，但不代表你的真实财务状态。

## 待闭环事项

- [ ] 添加你信任的 sources。
- [ ] 设置 transcript 处理流程。
- [ ] 填写个人 profile，或先使用示例 profile 体验系统。
- [ ] 运行第一次知识库健康检查。
