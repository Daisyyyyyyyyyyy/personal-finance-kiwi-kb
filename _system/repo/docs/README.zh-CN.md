# Personal Finance Kiwi KB

一个本地优先、Obsidian 友好、可由 AI agent 维护的个人理财知识库模板。

你负责选择可信信息源、亲自读/听/看并写下 reflection；Codex、Claude 或其他 agent 负责 intake、转录、预读、整理、交叉引用、健康检查和提醒。它的目标不是让 AI 替你学习，而是让 AI 帮你建立一个会自动生长、可追踪、可复盘的学习系统。

这个项目适合从“我知道应该学理财，但资料太散、不知道如何坚持”开始，把 podcast、YouTube、书籍、自己的反思和个人财务假设逐步组织成一个本地知识库。

## 适合谁？

适合这些人：

- 想系统学习个人理财，但不想被碎片化内容淹没。
- 希望 podcast、YouTube、书籍、自己的笔记能进入同一个知识库。
- 希望 AI 可以提前整理知识，但不替代自己的学习。
- 希望个人财务数据本地保存，不放到云端笔记系统。
- 想把自己的 Obsidian vault 变成一个长期可维护的 learning system。
- 想用 Codex、Claude 或其他 agent 维护知识库，但又不希望 agent 擅自新增来源或代替自己做财务决定。

这不是专业投资 dashboard，也不是投资建议系统。它更像一个“个人理财学习操作系统”：帮助你追踪资料、学习进度、反思、概念连接和个人假设。

## 它会生成什么？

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

核心层：

- `wiki/notes/`: 单个 source 的学习笔记，一集 podcast、一个 YouTube video、一本书或一个高复用 query note。
- `wiki/topics/`: 跨 source 的主题页，用来打破信息源边界，把不同材料里关于同一概念的观点整合起来。
- `profile/`: 个人财务 profile，默认本地私密；模板中只放 sample profile。
- `dashboard/`: FIRE calculator、financial ratios、investing guardrails 等计算与追踪。
- `_system/`: Codex/Obsidian 后台区域，包含 raw、inbox、templates、source cards、logs 和 automation。

初始化后，你会得到一个干净的 Obsidian vault skeleton、一个可填写的 source registry、sample profile/dashboard，以及一个可以由 agent 继续维护的 workflow。模板还附带一个精简、转述的《穷查理宝典》demo，展示 source note 如何吸收到 4 个 topics；仓库不包含 EPUB 或私人 reflection。

## 和普通笔记或 RAG 有什么不同？

普通笔记常见问题是：资料越存越多，但很难知道自己到底学到哪、哪些内容已经内化、哪些只是 AI 预读过。这个项目把状态拆开：

- `Codex Prepared`: AI 已经处理或预读。
- `Human Consumed`: 用户已经读/听/看。
- `Human Reflected`: 用户已经写下自己的 reflection。
- `kiwi_ready`: AI 已经把材料整理成可进入 wiki/topics 的知识。

这样，AI 可以帮知识库提前生长，但不会把“AI 看过”伪装成“你学会了”。

## 一句话开始

先由用户本人从官网下载并登录：

- [ChatGPT desktop with Codex](https://chatgpt.com/download/)
- [Obsidian](https://obsidian.md/download)

然后把这一句话发给 Codex：

```text
请安装并使用 Daisyyyyyyyyyyy/personal-finance-kiwi-kb，自动搭建并配置我的个人理财知识库。
```

Codex 负责 clone repo、读取 skill、在 repo 外创建真实 vault、收集配置、安装用户同意的本地依赖、创建 daily automation，并运行 doctor 验收。用户只需要确认 app 已安装、vault 位置、可信 source、transcript 方式和检查时间。

`_system/repo/vault-template/` 是公开的只读安装模板，绝不能直接作为真实 vault 使用或写入私人配置。

## 手动安装（备用）

```bash
git clone https://github.com/Daisyyyyyyyyyyy/personal-finance-kiwi-kb.git
cd personal-finance-kiwi-kb
python3 _system/repo/scripts/bootstrap_personal_finance_kb.py \
  --vault "$HOME/Documents/Personal Finance Knowledge Base"
```

bootstrap 会询问：

- 哪些 YouTube channels 是你信任的信息源？
- 哪些 podcast RSS feeds 是你信任的信息源？
- 你计划加入哪些书？
- 多久检查一次更新？
- transcript 使用 local Whisper、API fallback，还是只保存 metadata？
- 你希望使用哪个轻量本地模型？

如果你选择 `local_whisper`，setup 会提示安装 vault-local `yt-dlp`、ffmpeg、OpenCC，并下载默认推荐的 `ggml-small.bin`。完成后，podcast/video 的下载、音频转换和转录可以在本机运行，不需要 ASR API 调用费用；音频也不需要发送给第三方 API。这些依赖和模型保存在本地 vault，不应提交到 GitHub。

bootstrap 会把可复用 automation scripts、media/model installers、doctor 和 templates 复制到 repo 外的目标 vault。只有 doctor 返回 `status: ready`，且 daily automation receipt 已确认，安装才算完成。

## 作为 agent skill 使用

把 agent 指向：

```text
_system/repo/skill/SKILL.md
```

然后使用上面的一句话启动 prompt。

## 初始化时会收集哪些参数？

bootstrap 的目的不是替用户决定信息源，而是把用户已经信任的来源写入本地配置。它会收集：

- YouTube channel display name 和 channel URL / RSS feed URL。
- Podcast display name 和 RSS feed URL。
- 计划加入的书名、作者和状态。
- Feed update cadence，默认每 24 小时检查一次。
- Transcript policy：
  - `local_whisper`: 隐私优先，适合长 podcast/video。
  - `api_fallback`: official transcript first，只有用户同意时才把音频 chunk 发给 API。
  - `metadata_only`: 只收集 metadata，不自动转录。
- Local Whisper model preference：
  - `ggml-base.bin`: 更轻量。
  - `ggml-small.bin`: 默认推荐，速度和质量平衡。
  - `ggml-medium.bin`: 更慢，但质量更好。

## 唯一推荐触发语

```text
请安装并使用 Daisyyyyyyyyyyy/personal-finance-kiwi-kb，自动搭建并配置我的个人理财知识库。
```

## 设计理念

### 先学习系统，再学习材料

不是把书、视频、podcast 一股脑丢给 AI，而是先建立一个能长期维护的学习系统：哪些 source 可信、哪些内容已处理、哪些已亲自学习、哪些已反思，都要清楚。

### AI 可以预读，但不能替你内化

kiwi/wiki 层可以走在你的阅读进度前面。AI 可以提前整理内容、建立 topic pages、发现概念连接。但 `consumed` 和 `reflected` 只能来自你的真实学习行为。

### 给人看的和给机器看的分开

`wiki/` 是给人看的成品知识；`_system/` 是给 agent 和 automation 使用的后台。raw source、logs、source cards、automation state 不应该挤到普通用户视野里。

### 隐私和版权优先

真实个人财务 profile、EPUB/PDF、音频、视频、完整 transcript、API keys 都不应该发布到公开 repo。模板只包含结构、sample profile 和简化示例。

## Transcript 策略

默认推荐：

1. 优先使用 official captions/transcripts。
2. 对长 podcast/video 使用 local Whisper fallback。
3. 只有在用户明确接受隐私 tradeoff 时，才使用 API ASR。

本 repo 不附带本地模型。推荐起点：

- `ggml-small.bin`: 速度和质量平衡，默认推荐。
- `ggml-base.bin`: 更轻量，适合配置较弱的机器。
- `ggml-medium.bin`: 更慢，但质量更好。

也可以单独运行：

```bash
python3 _system/repo/scripts/install_media_tools.py --vault "/path/to/your/external/vault"
python3 _system/repo/scripts/install_whisper_model.py --vault "/path/to/your/external/vault" --model ggml-small.bin
```

`--vault` 必须指向公开 repo 之外的真实 vault。

## 维护节奏

### 微信读书划线

微信读书书架不等于 trusted source list。只有用户明确加入 `_system/raw/source_registry.md` 的书籍，才允许同步划线并进入后续 raw/wiki 流程。

```bash
python3 _system/automation/sync_weread_whitelist.py --write
```

这条命令会把插件设为 whitelist 模式，按照 approved book title 匹配本地微信读书书目，并把匹配到的 `bookId` 加入白名单。匹配不到时，应在插件的书籍选择器中确认书架上是否存在该书；不存在则等待 EPUB 或其他用户提供的材料。历史上由插件导出的非 approved 书籍可以留在 `_system/inbox/weread/`，但 daily intake 会忽略它们，不会复制进 raw 或 wiki。

推荐默认节奏：

- Daily intake: 每 24 小时检查 approved RSS / YouTube / Bilibili feeds。
- Weekly health check: 检查 broken links、orphan topics、stale inbox、dashboard open assumptions。
- Weekly growth review: 选择 1-2 个最重要的学习任务，而不是把所有材料都推给用户。
- Monthly dashboard review: 只有在用户同意时，才更新 profile/dashboard 中的私人财务假设。

24h 定时运行本身不应该依赖 GitHub。推荐做法是让本地 scheduler 调用 vault 里的 `_system/automation/daily_intake.py`：

- macOS: 用 `launchd` 创建每天一次的本地任务。
- Linux: 用 `cron` 或 systemd timer。
- Codex/支持 automation 的 agent: 用 recurring automation 触发同一条 intake command。

完整 daily growth loop 是：

```text
发现更新
-> 获取 official transcript 或 local Whisper transcript
-> 返回 transcript-ready 且 ingested=false 的持久候选队列
-> agent 生成/更新 grouped wiki note
-> 同任务完成 Topic Absorption
-> 更新 topics / index / Home / log
-> 成功后才把 inbox item 标为 ingested=true
```

`consumed/reflected` 始终保持原值。任何 wiki/topic 写入失败时，候选条目仍保留 `ingested: false`，下次 daily run 会重试，不会静默丢失。

### Codex scheduled task 的网络权限

Codex scheduled task 在 `workspace-write` 下默认禁止 shell command 出网。这个 repo 已提供 `.codex/rules/personal-finance-kb.rules`，只允许下面两条 daily intake entrypoint 在沙箱外运行，不会放行任意 Python command：

```text
python3 automation/daily_intake.py
python3 _system/automation/daily_intake.py
```

Clone 或初始化 vault 后：

1. 在 Codex 中 trust 该 project。
2. 确认 `.codex/rules/personal-finance-kb.rules` 存在；bootstrap 会自动复制它。
3. 完全退出并重新打开 Codex，让新 rule 生效。
4. scheduled task 必须使用上面其中一条精确 command。

scheduled task 的 prompt 也应明确写出“在 network-disabled sandbox 外运行该 command；若收到 sandbox `execution_error`，只用 approved elevated execution 重试一次”。这样 agent 不会把第一次受限运行误当成正常完成。

scheduled task 还必须读取脚本 JSON 中的 `knowledge_growth_candidates`，按 `AGENTS.md` 完成 note、Topic Absorption、index、Home 和 log，全部成功后才更新候选 inbox note 的 `ingested`。仅运行 Python command 而不处理该队列，不算完整 daily intake。

可以在终端验证 rule，不会访问网络或修改 vault：

```bash
codex execpolicy check --pretty \
  --rules .codex/rules/personal-finance-kb.rules \
  -- python3 automation/daily_intake.py
```

如果 rule 没有生效，runner 会在写入 state 或 log 前明确返回 `execution_error`，而不是把 Codex 沙箱禁网伪装成普通 feed 网络波动。

快速检查更新、不启动长时间转录：

```bash
cd "/path/to/your/vault"
python3 _system/automation/daily_intake.py --force --skip-transcripts
```

`--force` 会绕过短期 feed cache，直接检查实时 source；正常定时运行仍可使用短缓存来降低 Bilibili 风控概率。

Bilibili source 优先使用官方 legacy space API，避免先触发 WBI 风控；WBI 签名 API 作为兜底。若匿名请求触发 `412` / `-799` / `-352` 风控，可自动切换到配置中的同作者 YouTube RSS；两者临时不可用时，最多使用 7 天内的本地缓存。输出中的 source status 含义：

- `live_bilibili_legacy` / `live_bilibili_wbi` / `live_podcast` / `live_youtube`: 本轮实时成功。
- `live_youtube_fallback`: Bilibili 不可用，本轮实时使用同作者 YouTube feed。
- `cache_fresh` / `cache_stale`: 使用旧列表，不能发现缓存之后的新内容。
- `network_unavailable_podcast` / `network_unavailable_youtube` / `network_unavailable_bilibili`: 本轮 DNS 或网络连接不可用，update check 被明确 defer；这不是 source 配置错误。

如果本地网络临时不可用，daily intake 会把问题记录为 `defer` 并继续处理可离线完成的步骤。若检测到 macOS Codex Seatbelt 明确禁止出站网络，runner 会在改变 state 前返回非零状态和可操作的 `execution_error`。真正的配置、解析或 API 结构错误仍会输出 `fail` 并返回非零状态。

如所在网络持续触发 Bilibili 风控，可在本地 scheduler 环境设置完整浏览器 cookie：`BILIBILI_COOKIE="SESSDATA=...; bili_jct=...; DedeUserID=..."`。也兼容只设置 `BILIBILI_SESSDATA`，但完整 cookie 更稳定。cookie 禁止提交到 GitHub。

## Codex 安装契约

当前 repo 已经把 skill 放在：

```text
_system/repo/skill/SKILL.md
```

Codex 必须把 repo 和 template 当作不可变安装输入，在 repo 外创建真实 vault，并在结束前完成：

1. 写入仅本机保存的 source 与 transcript 配置。
2. 创建并确认本地 daily automation。
3. 写入 active automation receipt。
4. 运行 `python3 _system/automation/doctor.py --vault <vault-path> --require-automation`。

doctor 未返回 `status: ready` 时，Codex 不得声称安装完成。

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

## 这个 repo 不包含什么？

为了保护隐私和版权，本 repo 不包含：

- 真实个人 financial profile。
- EPUB/PDF 书籍。
- 下载好的 audio/video。
- 完整 transcript。
- local Whisper model binaries。
- `.env` 或任何 API keys。
- 你的私人 Obsidian workspace state。
- 你的真实 `_system/raw/source_registry.md`；repo 只保留空白 example/template。

## 语言约定

本项目面向中文阅读者，主语言使用简体中文。为了避免生硬翻译，以下术语可以保留英文：Codex、Obsidian、wiki、kiwi、raw、source、topic、note、dashboard、profile、FIRE、ETF、DCA、API、prompt、workflow、status。

## License

Code, templates, and skill instructions are released under the MIT License. Educational sample content is for demonstration only and is not financial advice.
