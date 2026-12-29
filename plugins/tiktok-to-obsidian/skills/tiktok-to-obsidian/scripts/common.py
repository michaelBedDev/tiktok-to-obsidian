"""Shared helpers: config loading, TikTok session, paths.

The config file lives at <vault>/.tiktok-to-obsidian/config.json (see config.example.json).
"""
import difflib
import json
import os
import re
import sys
import unicodedata

# Some libraries report usage by default. It has to be off before they load, so every script imports this first.
os.environ["ORT_DISABLE_TELEMETRY"] = "1"      # onnxruntime (OCR and Whisper's voice detection), to Microsoft
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"   # huggingface_hub (downloads the Whisper model)

DEFAULTS = {
    "browser": "chrome",          # chrome | chromium | brave | edge | firefox | opera | vivaldi | safari
    "browser_profile": None,      # profile name or full path; None = default profile
    "keyring": None,              # Linux only: GNOMEKEYRING | KWALLET | BASICTEXT; None = auto-detect
    "archive_folder": "TikTok",   # folder (relative to the vault) for one archive note per collection
    "work_dir": "~/.cache/tiktok-to-obsidian",
    "language": "en",             # language the notes are written in
    "whisper": {"enabled": True, "model": "small", "device": "auto"},  # device: auto | cuda | cpu
    "ocr": {"enabled": True, "with_speech": True},  # with_speech: also read the screen when someone is talking
    "collections": {},            # "<TikTok collection>": {"archive": "TikTok Japan", "targets": ["Trips/Japan tips.md"]}
}


def config_path(vault):
    return os.path.join(vault, ".tiktok-to-obsidian", "config.json")


def load_config(vault):
    vault = os.path.abspath(os.path.expanduser(vault))
    path = config_path(vault)
    if not os.path.exists(path):
        sys.exit(f"No config at {path}. Copy config.example.json there and edit it (the skill does this on first run).")
    cfg = json.load(open(path))
    merged = {**DEFAULTS, **cfg}
    merged["whisper"] = {**DEFAULTS["whisper"], **cfg.get("whisper", {})}
    merged["ocr"] = {**DEFAULTS["ocr"], **cfg.get("ocr", {})}
    merged["vault"] = vault
    merged["work_dir"] = os.path.abspath(os.path.expanduser(merged["work_dir"]))
    os.makedirs(merged["work_dir"], exist_ok=True)
    return merged


def browser_cookies(cfg):
    """Cookie jar from the user's own browser session (read locally, never sent anywhere but tiktok.com)."""
    from yt_dlp.cookies import extract_cookies_from_browser
    profile = cfg["browser_profile"]
    if profile and (profile.startswith("~") or profile.startswith("/")):
        profile = os.path.expanduser(profile)
    try:
        return extract_cookies_from_browser(cfg["browser"], profile=profile, keyring=cfg["keyring"])
    except (OSError, ValueError) as e:
        sys.exit(f"Could not read the {cfg['browser']} session: {e}. Check browser, browser_profile and keyring in the config.")


def tiktok_session(jar):
    from curl_cffi import requests
    s = requests.Session(impersonate="chrome")
    for c in jar:
        if "tiktok" in c.domain:
            s.cookies.set(c.name, c.value, domain=c.domain)
    return s


def video_url(author, vid):
    return f"https://www.tiktok.com/@{author}/video/{vid}"


def place(item):
    """The place the author tagged, e.g. "Kyoto, Japan" (empty if there is none)."""
    poi = item.get("poi") or {}
    parts = []
    for key in ("name", "address", "city", "country"):
        value = (poi.get(key) or "").strip()
        if value and not any(value in p for p in parts):
            parts = [p for p in parts if p not in value] + [value]
    return ", ".join(parts)


def norm(t):
    """Lowercase words without accents or punctuation (OCR often loses both)."""
    t = "".join(ch for ch in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(ch))
    return re.sub(r"[^\w]+", " ", t).strip()


def not_spoken(lines, speech):
    """On-screen lines that say something the speech does not: a shop name, a price, an address.

    Plain captions repeat the speech and are dropped. OCR misreads letters and glues words together
    ("andIhadthebesttime"), so a word also counts as spoken if it is close to one that was said, or if
    nearly all of it appears in the speech written without spaces.
    """
    spoken = set(norm(speech).split())
    glued = norm(speech).replace(" ", "")

    def is_new(word):
        if word in spoken:
            return False
        if any(ch.isdigit() for ch in word):
            return word.isdigit() or word not in glued
        if len(word) < 4 or difflib.get_close_matches(word, spoken, 1, 0.8):
            return False
        grams = [word[i:i + 4] for i in range(len(word) - 3)]
        return sum(g in glued for g in grams) < 0.8 * len(grams)

    return [line for line in lines if any(is_new(w) for w in norm(line).split())]


def subtitles_to_text(raw):
    if raw.lstrip().startswith("{"):  # some subtitles come as JSON {"utterances": [...]}
        try:
            return " ".join(u.get("text", "") for u in json.loads(raw).get("utterances", []))
        except ValueError:
            pass
    lines, prev = [], None
    for line in raw.splitlines():
        line = line.strip()
        if not line or line == "WEBVTT" or "-->" in line or line.isdigit():
            continue
        if line != prev:
            lines.append(line)
        prev = line
    return " ".join(lines)


def original_first(infos):
    """TikTok's subtitles, what was really said before its machine translations (Source "MT")."""
    return sorted(infos, key=lambda x: x.get("Source") == "MT")
