---
name: tiktok-to-obsidian
description: Turn the TikToks you saved into collections into Obsidian notes - not a pile of links, but the actual tips, places, songs and tools, distilled into the notes you already have, plus one archive note per collection. Only new videos on each run. Use when the user asks to import, process, sync or summarize their saved TikToks, TikTok favorites or TikTok collections into Obsidian or Markdown notes.
---

## The idea

People save hundreds of TikToks "for later" and never watch them again. This skill **watches them for you**: for each saved video it reads the description, the speech (TikTok's subtitles or Whisper) and the on-screen text (OCR), and then you, the agent, **extract what is useful** into the user's notes. A video that says "get a Suica card on your phone" ends up as a line `- [ ] Add Suica to Apple Wallet` in the user's Japan trip note, with a link to the video. Ten videos saying the same thing become one line.

Two layers:

1. **Distilled** — facts, tips, places, songs, tools… written into the user's existing notes (the `targets` of each collection in the config). Each fact links to its best 1–2 videos with `· [video](url)`. Never repeat what the note already says; if two videos contradict each other, write both views.
2. **Archive** — `<archive_folder>/<archive title>.md`: one line per video, `- [short title · @author](url) — what the video is, in one sentence`, grouped by topic under `##`, newest first. Videos with nothing useful ("this is cool") only go here, under `## Other`.

**A video is done when its URL appears in any note of the archive folder.** That is the only state, so each run only processes new videos.

Write in the language set in the config. Follow the vault's own conventions (read its `CLAUDE.md`, `README` or a few notes first): headings, emoji, frontmatter, link style.

## First run: setup

1. Ask for the vault path and the browser where the user is logged in to TikTok (Chrome, Brave, Firefox, Edge, Safari…). On Linux, if cookie decryption fails, set `keyring` (`GNOMEKEYRING` or `KWALLET`). Non-default browser profile → `browser_profile` (name or full path).
2. Copy `config.example.json` (next to this file) to `<vault>/.tiktok-to-obsidian/config.json` and fill it in. No NVIDIA GPU → leave `whisper.device` on `auto` (falls back to CPU) and keep a small model (`small` or `base`). Whisper can also be disabled: about half of TikToks already carry TikTok's own subtitles.
3. Run sync (step 1 below) to list the collections. Look at the vault structure and **propose** where each collection's distilled info should go (existing notes first; a new note only when nothing fits) and the archive note title. Ask the user to confirm, then write the `collections` mapping into the config.

Requirements the user needs installed: [uv](https://docs.astral.sh/uv/) and ffmpeg. Everything else is pulled by `run.sh` into a throwaway environment.

Limits to tell the user about when they apply: only **collections** are read, not loose favorites (they can add those videos to a collection in TikTok first), and Windows is not supported.

## Each run

`S=<this skill folder>/scripts`, `V=<vault>`.

1. **Sync** — what is new:
   ```bash
   $S/run.sh sync.py "$V"
   ```
   Prints new videos per collection and writes `pending.json`. Collections not in the config are flagged: ask the user where they go before processing them. Nothing new → say so and stop.
2. **Extract** — in the background (roughly 5–15 s per video; music videos without speech take longer because of OCR):
   ```bash
   nohup $S/run.sh extract.py "$V" >> <work_dir>/log.txt 2>&1 &
   ```
   Optional: collection names to do those first; `--limit N` to try a few. Watch the log for `== `, `ERROR`, `DONE`. Resumable: just run it again. Failed downloads (deleted or private videos) stay out of the archive and are retried next time.
   To read a collection again with a newer version of the script, run sync first (the photo links expire), then `extract.py "$V" "<collection>" --redo` and `compile.py … --all`. Then add to the notes only what they do not say yet.
3. **Read** — one collection at a time:
   ```bash
   python3 -I $S/compile.py "$V" "<collection>" /tmp/<col>.md /tmp/<col>-draft.md [--short]
   ```
   Big collections are split into `/tmp/<col>.md`, `/tmp/<col>-2.md`…: the script says how many, and you read them all. `place:` is the location the author tagged. `screen:` has names and prices nobody says out loud, but OCR misreads letters and glues words, so check a name before writing it down.
   Write one draft line per video in `/tmp/<col>-draft.md`:
   `<id> | <author> | <Section> | <short title> | <one sentence> || <what you distilled, or ->`
   Use `--short` for large inspiration-type collections (sports clips, outfits, setups) and only dig into the videos whose speech contains advice. If text is not enough (a song with no title, a purely visual video), download it with yt-dlp and look at 2–3 frames.
4. **Distill** into the target notes: read each note first and add only what is new, in the right section. Write links as `[video](v:<id>)` and resolve them:
   ```bash
   python3 -I $S/archive.py links "$V" "<note>.md" ...
   ```
5. **Archive**:
   ```bash
   python3 -I $S/archive.py add "$V" /tmp/<col>-draft.md "<archive title>" "<intro line for a new note>"
   ```
   Keep an index note in the archive folder linking every archive note to its distilled notes.
6. **Check**: every id in `pending.json` that extracted fine is now in an archive note; no `(v:` left; links resolve. Then tell the user, briefly, the most interesting things that came out.

## Things that save time

- TikTok's official data export does **not** say which video is in which collection; `sync.py` uses the web API with the user's own browser session instead.
- Tesseract is useless for text over photos; RapidOCR works. When someone is talking, most on-screen text repeats the speech, so `extract.py` keeps only the lines that add something. `"with_speech": false` under `ocr` skips those videos and is faster, but loses shop names and prices.
- Some TikTok subtitles come as JSON (`{"utterances": …}`); `extract.py` handles both formats.
- Age-restricted videos need the session cookies for the download too; `extract.py` writes a temporary cookie file and deletes it at the end.
- Respect the user's data: cookies never leave their machine (they are only sent to tiktok.com), videos are deleted right after processing, and nothing is published anywhere.
