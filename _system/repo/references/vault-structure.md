# Vault Structure Reference

This reference explains the clean public template layout.

```text
vault-template/
├── 00_Home.md
├── AGENTS.md
├── README.md
├── wiki/
│   ├── notes/
│   └── topics/
├── dashboard/
├── profile/
└── _system/
    ├── raw/
    ├── inbox/
    ├── templates/
    └── automation/
```

Design goals:

- Human-facing pages are easy to find.
- Agent/backend files are under `_system/`.
- Raw source files stay local and are not published.
- Sample files are clearly marked `sample: true`.

Avoid publishing:

- EPUB/PDF books.
- Downloaded audio/video.
- Full transcripts.
- API keys.
- Local models.
- User logs and private profile data.
