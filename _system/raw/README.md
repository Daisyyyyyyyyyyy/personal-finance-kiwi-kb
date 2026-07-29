# Raw Sources

`raw/` 只存放用户已经批准的信息源和原始导入材料。

原则：

- 用户决定哪些来源可信。
- AI 不可擅自添加新的可信来源。
- 原始材料尽量不可变。
- 机器生成内容必须明确标记。
- 长期知识对象是 transcript、source card、human note 和 wiki topic；音频/视频文件在早期流水线阶段保留，稳定后可按 `automation/media_retention_policy.md` 清理。

推荐结构：

```text
raw/podcasts/{source-slug}/{YYYY-MM-DD}-{episode-slug}/
  source.md
  transcript.md
  machine_summary.md
  my_note.md

raw/youtube/{source-slug}/{YYYY-MM-DD}-{video-slug}/
  source.md
  transcript.md
  machine_summary.md
  my_note.md

raw/books/{book-slug}/
  source.md
  reading_notes.md
  my_note.md
```
