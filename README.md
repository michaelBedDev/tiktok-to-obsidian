# TikTok → Obsidian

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
your browser session ─► list your collections and their videos (only the new ones)
                     ─► for each video: description + speech + on-screen text
                            speech: TikTok's own subtitles, or Whisper
                            on-screen text: OCR (if someone is talking, only what they don't say out loud)
                     ─► Claude reads them and writes:
                            1. the useful bits into your existing notes
                            2. one archive note per collection (one line per video)
```

- **Only new videos each run.** A video is done when its link is in the archive folder. Nothing else to keep in sync.
- **Your existing notes, your style.** It reads your vault first and follows its conventions. On the first run it proposes where each collection goes and asks you.
- **Why not the official data export?** TikTok's export lists your favorites and the *names* of your collections, but not which video is in which collection. The plugin uses TikTok's web API with your own logged-in browser session instead.
- **Private.** Cookies are read locally and only sent to tiktok.com. Videos are downloaded to a temp folder and deleted right after. The scripts upload nothing and turn off the telemetry of the libraries they use; the only other downloads are the Python packages and the Whisper model. Claude does read the extracted texts and your notes, as in any Claude Code session.

## Install

You need [Claude Code](https://claude.com/claude-code), [uv](https://docs.astral.sh/uv/) and ffmpeg. An NVIDIA GPU makes Whisper faster but is optional (about half of TikToks already carry subtitles).

```
/plugin marketplace add michaelBedDev/tiktok-to-obsidian
/plugin install tiktok-to-obsidian@tiktok-to-obsidian
```

Then, in your vault (or anywhere):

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

## License

MIT
