# Vault Structure Reference

This reference explains the clean public template layout. The bundled
`vault-template/` is immutable installer input. Bootstrap must copy it to a
vault outside the cloned repository before any personal setup is written.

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
- The copied vault has its own privacy-first `.gitignore`.

Avoid publishing:

- EPUB/PDF books.
- Downloaded audio/video.
- Full transcripts.
- API keys.
- Local models.
- User logs and private profile data.
