"""Turn each pending TikTok into a small text file: description + speech + on-screen text.

Usage: run.sh extract.py <vault> [collection ...] [--limit N]

Sources, cheapest first:
  1. the description and music (already in the API data)
  2. speech: TikTok's own subtitles when the video has them, otherwise Whisper (optional)
  3. on-screen text with RapidOCR (optional), only for photo carousels and videos with little or no speech
     (on videos with speech the on-screen text usually repeats the subtitles)

Output: <work>/texts/<id>.txt. Resumable: <work>/state.json remembers finished ids.
Videos are downloaded to a temp folder and deleted right after.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I mode does not add the script dir
from common import browser_cookies, load_config, tiktok_session, video_url

args = sys.argv[1:]
limit = None
if "--limit" in args:
    i = args.index("--limit"); limit = int(args[i + 1]); del args[i:i + 2]
cfg = load_config(args[0])
wanted = args[1:]
work = cfg["work_dir"]
os.makedirs(f"{work}/texts", exist_ok=True)
os.makedirs(f"{work}/tmp", exist_ok=True)

jar = browser_cookies(cfg)
s = tiktok_session(jar)

# A cookie file for yt-dlp (age-restricted videos need the session). Deleted at the end.
from yt_dlp import YoutubeDL
from yt_dlp.cookies import YoutubeDLCookieJar
COOKIES = f"{work}/cookies.txt"
_jar = YoutubeDLCookieJar(COOKIES)
for c in jar:
    if "tiktok" in c.domain:
        _jar.set_cookie(c)
_jar.save(ignore_discard=True, ignore_expires=True)
os.chmod(COOKIES, 0o600)

# ---------- Whisper (optional) ----------
model = None
gpu_lock = threading.Lock()
if cfg["whisper"]["enabled"]:
    from faster_whisper import WhisperModel
    device = cfg["whisper"]["device"]
    name = cfg["whisper"]["model"]
    tries = [("cuda", "float16"), ("cpu", "int8")] if device == "auto" else [(device, "float16" if device == "cuda" else "int8")]
    for dev, ctype in tries:
        try:
            model = WhisperModel(name, device=dev, compute_type=ctype)
            # warm-up catches missing CUDA libraries early
            list(model.transcribe(__import__("numpy").zeros(16000, dtype="float32"))[0])
            print(f"Whisper: {name} on {dev}", flush=True)
            break
        except Exception as e:  # noqa: BLE001
            print(f"Whisper on {dev} unavailable ({type(e).__name__}); trying next option", flush=True)
            model = None

# ---------- OCR (optional) ----------
_local = threading.local()


def ocr(img):
    if not hasattr(_local, "engine"):
        from rapidocr_onnxruntime import RapidOCR
        _local.engine = RapidOCR()
    result, _ = _local.engine(img)
    return [r[1] for r in (result or []) if float(r[2]) >= 0.8 and sum(ch.isalpha() for ch in r[1]) >= 3]


def norm(t):
    return re.sub(r"[^\w]+", " ", unicodedata.normalize("NFKC", t).lower()).strip()


def ocr_images(paths):
    seen, out = set(), []
    with ThreadPoolExecutor(4) as ex:
        for lines in ex.map(ocr, paths):
            for line in lines:
                k = norm(line)
                if len(k) >= 4 and k not in seen:
                    seen.add(k); out.append(line)
    return out


# ---------- state ----------
state_lock = threading.Lock()
state_path = f"{work}/state.json"
state = json.load(open(state_path)) if os.path.exists(state_path) else {}


def save_state(vid, value):
    with state_lock:
        state[vid] = value
        tmp = state_path + ".tmp"
        json.dump(state, open(tmp, "w"), ensure_ascii=False)
        os.replace(tmp, state_path)


# ---------- speech ----------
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


def tiktok_subtitles(item):
    infos = (item.get("video") or {}).get("subtitleInfos") or []
    # prefer the language the notes are written in, then English
    lang = cfg["language"]
    infos.sort(key=lambda x: (0 if (x.get("LanguageCodeName") or "").startswith(lang) else
                              1 if (x.get("LanguageCodeName") or "").startswith("eng") else 2))
    for info in infos:
        try:
            r = s.get(info["Url"], timeout=30)
            if r.status_code == 200 and r.text.strip():
                return subtitles_to_text(r.text), info.get("LanguageCodeName")
        except Exception:  # noqa: BLE001
            pass
    return None, None


def audio_array(path):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def whisper(path):
    if model is None:
        return None, None
    audio = audio_array(path)
    if len(audio) < 16000:
        return None, None
    with gpu_lock:
        segments, info = model.transcribe(audio, vad_filter=True, beam_size=1)
        text = " ".join(x.text.strip() for x in segments).strip()
    return (text or None), info.language


# ---------- one video ----------
def process(item, collection):
    vid = item["id"]
    author = (item.get("author") or {}).get("uniqueId", "")
    music = item.get("music") or {}
    tmp = tempfile.mkdtemp(prefix="tt", dir=f"{work}/tmp")
    try:
        head = [f"id: {vid}", f"collection: {collection}", f"url: {video_url(author, vid)}", f"author: @{author}",
                f"published: {time.strftime('%Y-%m-%d', time.gmtime(int(item.get('createTime') or 0)))}",
                f"duration: {(item.get('video') or {}).get('duration') or 0}s",
                f"music: {music.get('title', '')} — {music.get('authorName', '')}",
                f"description: {(item.get('desc') or '').strip()}"]
        body = []
        if item.get("imagePost"):
            head.append("type: photo carousel")
            images = []
            for n, im in enumerate(item["imagePost"].get("images") or []):
                for u in (im.get("imageURL") or {}).get("urlList") or []:
                    try:
                        r = s.get(u, timeout=30)
                        if r.status_code == 200:
                            p = f"{tmp}/{n:02d}.jpg"
                            open(p, "wb").write(r.content)
                            images.append(p)
                            break
                    except Exception:  # noqa: BLE001
                        pass
            text = ocr_images(images) if cfg["ocr"]["enabled"] else []
            body.append(f"## text in the photos ({len(images)} photos)\n" + "\n".join(text))
        else:
            speech, lang = tiktok_subtitles(item)
            source = f"TikTok subtitles ({lang})" if speech else None
            need_video = (not speech and model is not None) or cfg["ocr"]["enabled"]
            video = None
            if need_video:
                with YoutubeDL({"quiet": True, "no_warnings": True, "format_sort": ["+size", "+br"],
                                "outtmpl": f"{tmp}/v.%(ext)s", "noprogress": True, "cookiefile": COOKIES}) as ydl:
                    ydl.download([video_url(author, vid)])
                video = (glob.glob(f"{tmp}/v.*") or [None])[0]
            if not speech and video:
                speech, lang = whisper(video)
                source = f"whisper ({lang})" if speech else "no speech"
            body.append(f"## speech [{source or 'no speech'}]\n{speech or '(none)'}")
            if video and cfg["ocr"]["enabled"] and len(speech or "") < 150:
                subprocess.run(["ffmpeg", "-loglevel", "error", "-i", video, "-vf", "fps=1/2,mpdecimate,scale=540:-2",
                                "-fps_mode", "vfr", f"{tmp}/f%03d.png"], check=False)
                body.append("## on-screen text (OCR)\n" + "\n".join(ocr_images(sorted(glob.glob(f"{tmp}/f*.png")))))
        open(f"{work}/texts/{vid}.txt", "w", encoding="utf-8").write("\n".join(head) + "\n\n" + "\n\n".join(body) + "\n")
        save_state(vid, "ok")
        return f"ok {vid}"
    except Exception as e:  # noqa: BLE001
        save_state(vid, f"error: {type(e).__name__}: {str(e)[:200]}")
        return f"ERROR {vid} {e}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


collections = {c["name"]: c for c in json.load(open(f"{work}/collections.json"))["collections"]}
pending = json.load(open(f"{work}/pending.json")) if os.path.exists(f"{work}/pending.json") else None
order = wanted or (list(pending) if pending is not None else list(collections))
try:
    for name in order:
        col = collections[name]
        items = json.load(open(f"{work}/items/{col['collectionId']}.json"))
        if pending is not None:
            ids = set(pending.get(name, []))
            items = [it for it in items if it["id"] in ids]
        todo = [it for it in items if state.get(it["id"]) != "ok"]
        if limit:
            todo = todo[:limit]
        print(f"== {name}: {len(todo)} to do", flush=True)
        with ThreadPoolExecutor(3) as ex:
            for i, r in enumerate(ex.map(lambda it: process(it, name), todo), 1):
                print(f"[{name} {i}/{len(todo)}] {r}", flush=True)
finally:
    os.remove(COOKIES)
print("DONE", flush=True)
