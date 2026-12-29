# TikTok → Obsidian

[![tests](https://github.com/michaelBedDev/tiktok-to-obsidian/actions/workflows/tests.yml/badge.svg)](https://github.com/michaelBedDev/tiktok-to-obsidian/actions/workflows/tests.yml)

**You saved 1,300 TikToks "for later". You never watched them again.**

This is a [Claude Code](https://claude.com/claude-code) plugin that watches them for you and writes down what matters, in the notes you already have.

Not a pile of links. If a video says *"put your Suica card in Apple Wallet before you land"*, that becomes one line in your Japan trip note, with a link to the video. Ten videos saying the same thing become one line.

[Español](README.es.md)

## Before and after

**Before:** a TikTok collection called *Japan* with 253 videos.

**After:** a note like this, plus one archive note listing every video in one sentence:

```markdown
## Before you go
- [ ] 🛂 Fill in **Visit Japan Web** at home: you land with the QR and take the fast lane · [video](…) · [video](…)
- [ ] 🏨 **Book hotels before flights**, with free cancellation: hotels go up faster · [video](…)

## Getting around
- 🎫 **The JR Pass rarely pays off anymore** for Tokyo–Kyoto–Osaka: use Suica and pay per ride · [video](…)
- 🗻 **Mount Fuji from the Shinkansen:** Tokyo → Kyoto, right side (**seat E**) · [video](…)

## Survival Japanese
- 🙋 **Sumimasen** — excuse me; to call the waiter, raise your hand a little (or they never come)
- 🍙 At the konbini: *Atatamemasu ka?* = shall I heat it up? · *Fukuro wa irimasu ka?* = do you need a bag?
```

It works for any kind of collection: songs to learn on the piano (with chord charts read from the screen), 3D printing settings, homelab tools, recipes, workouts…

## How it works

```
  YOUR BROWSER, logged in to TikTok
              │  your session, no password
              ▼
      ┌───────────────┐
      │ 1. sync       │  your collections,
      │               │  only the new videos
      └───────┬───────┘
              ▼
      ┌───────────────┐  speech: subtitles or Whisper
      │ 2. extract    │  on-screen text: OCR
      │               │  the tagged place
      └───────┬───────┘
              ▼
      ┌───────────────┐
      │ 3. Claude     │  keeps what is useful,
      │ reads the text│  merges what is repeated
      └───────┬───────┘
              ▼
      ┌───────────────┐
      │ 4. your notes │  one line per tip, with its link,
      │               │  and one archive note per collection
      └───────────────┘
```

Steps 1 and 2 run on your computer. In step 3 Claude gets the text, not the video.

- **Only new videos each run.** A video is done when its link is in the archive folder. Nothing else to keep in sync.
- **Your existing notes, your style.** It reads your vault first and follows its conventions. On the first run it proposes where each collection goes and asks you.
- **Why not the official data export?** TikTok's export lists your favorites and the *names* of your collections, but not which video is in which collection. The plugin uses TikTok's web API with your own logged-in browser session instead.
- **Private.** Cookies are read locally and only sent to tiktok.com. Videos are downloaded to a temp folder and deleted right after. The scripts upload nothing and turn off the telemetry of the libraries they use; the only other downloads are Python, its packages and the Whisper model. Claude does read the extracted texts and your notes, as in any Claude Code session.

## Where it works

| System | Status |
| --- | --- |
| Linux | Tested: 260 videos in a row, none failed |
| macOS 15 or later, Apple Silicon | Not tested yet. [Tell me how it goes](https://github.com/michaelBedDev/tiktok-to-obsidian/issues) |
| macOS on Intel | No: one of the libraries no longer supports it |
| Windows | No |

It reads **collections, not loose favorites**. If you save without a collection, add those videos to one in TikTok first.

## Install

You need [Claude Code](https://claude.com/claude-code), [uv](https://docs.astral.sh/uv/) and ffmpeg. An NVIDIA GPU makes Whisper faster but is optional (about half of TikToks already carry subtitles).

Paste this in your terminal:

```bash
claude plugin marketplace add michaelBedDev/tiktok-to-obsidian && claude plugin install tiktok-to-obsidian@michaelbeddev
```

Then open Claude Code in your vault (or anywhere) and ask:

> Import my saved TikToks into my Obsidian vault at ~/Notes

Make sure you are logged in to tiktok.com in your browser (Chrome, Brave, Firefox, Edge, Safari…). The first run asks which browser and where each collection should go, and writes `<vault>/.tiktok-to-obsidian/config.json`. After that, just say *"update my TikToks"*.

## What to expect

- Around 5–15 seconds per video to extract (in the background). Music videos take longer because of OCR.
- My first run: 1,324 videos in 44 collections, a couple of hours of extraction and a long Claude session to read and distill them. Later runs only touch what you saved since.
- Some videos are deleted or private by the time you run it; they are skipped and retried next time.

## Configuration

See [`config.example.json`](plugins/tiktok-to-obsidian/skills/tiktok-to-obsidian/config.example.json).

| Key | What it does |
| --- | --- |
| `browser`, `browser_profile`, `keyring` | Where your TikTok session is. On Linux, set `keyring` to `GNOMEKEYRING` or `KWALLET` if cookies can't be decrypted. |
| `archive_folder` | Folder in the vault for the archive notes (default `TikTok`). |
| `language` | Language your notes are written in. |
| `whisper` | `enabled`, `model` (`base`, `small`, `large-v3-turbo`…), `device` (`auto`, `cuda`, `cpu`). |
| `ocr` | `enabled`; `with_speech` (default `true`) also reads the screen when someone is talking. Slower, but it catches shop names and prices. |
| `collections` | Per TikTok collection: the archive note title and the notes to distill into. |

The scripts work without Claude too (`scripts/sync.py`, `extract.py`, `compile.py`, `archive.py`); Claude does the reading and writing.

## Caveats

- This uses TikTok's internal web endpoints, which can change without notice. It only reads **your own** account, with **your own** session, at a polite pace.
- It does not redistribute anyone's videos: your notes only link to them.
- Check TikTok's terms for your use case. Use at your own risk.

## Contributing

It started as a tool for my own trip, so there is plenty to improve: loose favorites, other sources, macOS. See [CONTRIBUTING.md](CONTRIBUTING.md) for how to help and [CHANGELOG.md](CHANGELOG.md) for what has changed.

## License

[MIT](LICENSE)
