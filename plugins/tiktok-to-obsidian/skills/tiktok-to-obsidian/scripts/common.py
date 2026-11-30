"""Shared helpers: config loading, TikTok session, paths.

The config file lives at <vault>/.tiktok-to-obsidian/config.json (see config.example.json).
"""
import json
import os
import sys

DEFAULTS = {
    "browser": "chrome",          # chrome | chromium | brave | edge | firefox | opera | vivaldi | safari
    "browser_profile": None,      # profile name or full path; None = default profile
    "keyring": None,              # Linux only: GNOMEKEYRING | KWALLET | BASICTEXT; None = auto-detect
    "archive_folder": "TikTok",   # folder (relative to the vault) for one archive note per collection
    "work_dir": "~/.cache/tiktok-to-obsidian",
    "language": "en",             # language the notes are written in
    "whisper": {"enabled": True, "model": "small", "device": "auto"},  # device: auto | cuda | cpu
    "ocr": {"enabled": True},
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
    return extract_cookies_from_browser(cfg["browser"], profile=profile, keyring=cfg["keyring"])


def tiktok_session(jar):
    from curl_cffi import requests
    s = requests.Session(impersonate="chrome")
    for c in jar:
        if "tiktok" in c.domain:
            s.cookies.set(c.name, c.value, domain=c.domain)
    return s


def video_url(author, vid):
    return f"https://www.tiktok.com/@{author}/video/{vid}"
