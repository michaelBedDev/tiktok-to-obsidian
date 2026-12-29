# Contributing

This is a small personal project. Bug reports and small pull requests are welcome, in English or Spanish.

## Reporting a bug

Open an [issue](https://github.com/michaelBedDev/tiktok-to-obsidian/issues) with:

- your system and browser;
- the step that failed (`sync`, `extract`, `compile` or `archive`) and its error.

**Never paste cookies, `cookies.txt` or your whole log.** Cookies give access to your TikTok account, and the log lists the videos you saved.

## Changing the code

```bash
uv run --no-project --python 3.13 --with pytest pytest tests
uvx ruff check .
```

The tests use made-up videos: they need neither a TikTok account nor the network. If you fix a bug, add a test that fails without the fix. Do not add real videos, transcripts or usernames.

| Script | What it does |
| --- | --- |
| `sync.py` | Lists your collections and works out which videos are new |
| `extract.py` | Turns each video into a text file: description, speech, on-screen text |
| `compile.py` | Bundles those texts for the AI to read |
| `archive.py` | Writes the archive notes and resolves the links |
| `SKILL.md` | What Claude is told to do, step by step |

## Ideas that would help

- **Loose favorites**, not only collections.
- **Other sources**, such as YouTube playlists. `sync.py` and `extract.py` are the ones that know about TikTok. Open an issue before starting, so we agree on the shape.
- **Trying it on macOS** and telling how it went.
- **Pointing out contradictions** between videos.

A server or an account system is out of scope: your TikTok session should not leave your computer.
