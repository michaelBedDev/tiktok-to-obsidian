# Changelog

## 0.2.1 - 2026-12-29

- Reading the on-screen text takes half the time and gives the same text. The engines were competing for the processor.
- Fixed library versions, so a change in one of them does not break your install. Only yt-dlp stays open, because it has to keep up with TikTok.
- `run.sh` ignores any Python project in the folder you run it from.
- If your account has no collections, sync now says so and explains what to do.
- The README says where it works and what it does not do.
- Automatic tests on every change.

## 0.2.0 - 2026-12-29

- Long videos are read whole. The speech used to be cut at 1,500 characters.
- The place tagged by the author is read.
- The on-screen text is read also when someone is talking, keeping only what they do not say.
- The original subtitles are used before TikTok's machine translations.
- If TikTok does not answer, sync stops instead of taking the collection as empty.
- The telemetry of the libraries is turned off.

## 0.1.0 - 2026-11-30

- First version.
