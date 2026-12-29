"""Turn each pending TikTok into a small text file: description + speech + on-screen text.

Usage: run.sh extract.py <vault> [collection ...] [--limit N] [--redo]

Sources, cheapest first:
  1. the description and music (already in the API data)
  2. speech: TikTok's own subtitles when the video has them, otherwise Whisper (optional)
  3. on-screen text with RapidOCR (optional). When someone is talking, only the lines that add something
     to the speech are kept: names, prices, addresses (ocr.with_speech = false skips those videos)

Output: <work>/texts/<id>.txt. Resumable: <work>/state.json remembers finished ids.
--redo processes the given collections again, also the videos already in the archive, unless this version
of the script already did them.
Videos are downloaded to a temp folder and deleted right after.
"""
import atexit
import glob
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I mode does not add the script dir
from common import (browser_cookies, load_config, norm, not_spoken, original_first, place, subtitles_to_text,
                    tiktok_session, video_url)

args = sys.argv[1:]
redo = "--redo" in args
if redo:
    args.remove("--redo")
limit = None
if "--limit" in args:
    i = args.index("--limit")
    limit = int(args[i + 1])
    del args[i:i + 2]
cfg = load_config(args[0])
wanted = args[1:]
if redo and not wanted:
    sys.exit("--redo needs the collections to process again")
work = cfg["work_dir"]
os.makedirs(f"{work}/texts", exist_ok=True)
os.makedirs(f"{work}/tmp", exist_ok=True)

jar = browser_cookies(cfg)
s = tiktok_session(jar)

# A cookie file for yt-dlp (age-restricted videos need the session). Only the user can read it, and it is
# deleted however the script ends.
from yt_dlp import YoutubeDL  # noqa: E402  # slow to load, so only after the config is known to be fine
from yt_dlp.cookies import YoutubeDLCookieJar  # noqa: E402

COOKIES = f"{work}/cookies.txt"


def remove_cookies():
    if os.path.exists(COOKIES):
        os.remove(COOKIES)


atexit.register(remove_cookies)
signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # a plain kill would skip atexit
remove_cookies()
os.close(os.open(COOKIES, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600))
_jar = YoutubeDLCookieJar(COOKIES)
for c in jar:
    if "tiktok" in c.domain:
        _jar.set_cookie(c)
_jar.save(ignore_discard=True, ignore_expires=True)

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
# By default each engine uses every core, so several at once slow each other down. One thread per engine and one
# pool for all the videos reads the same text in half the time. More engines than this were slower again.
_local = threading.local()
ocr_pool = ThreadPoolExecutor(max(2, (os.cpu_count() or 4) * 3 // 8))


def ocr(img):
    if not hasattr(_local, "engine"):
        from rapidocr_onnxruntime import RapidOCR
        _local.engine = RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1)
    result, _ = _local.engine(img)
    return [r[1] for r in (result or []) if float(r[2]) >= 0.8 and sum(ch.isalpha() for ch in r[1]) >= 3]


def ocr_images(paths):
    seen, out = set(), []
    for lines in ocr_pool.map(ocr, paths):
        for line in lines:
            k = norm(line)
            if len(k) >= 4 and k not in seen:
                seen.add(k)
                out.append(line)
    return out


# ---------- state ----------
DONE = "ok v2"  # change it when the texts get better, so --redo knows which ones are old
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
def tiktok_subtitles(item):
    for info in original_first((item.get("video") or {}).get("subtitleInfos") or []):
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
        if place(item):
            head.append(f"place: {place(item)}")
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
            expected = len(item["imagePost"].get("images") or [])
            if len(images) < expected:  # an expired link would otherwise leave an empty text marked as done
                raise RuntimeError(f"only {len(images)} of {expected} photos downloaded; run sync.py again")
            text = ocr_images(images) if cfg["ocr"]["enabled"] else []
            body.append(f"## text in the photos ({len(images)} photos)\n" + "\n".join(text))
        else:
            speech, lang = tiktok_subtitles(item)
            source = f"TikTok subtitles ({lang})" if speech else None
            need_ocr = cfg["ocr"]["enabled"] and (cfg["ocr"]["with_speech"] or len(speech or "") < 150)
            need_video = need_ocr or (not speech and model is not None)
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
            talking = len(speech or "") >= 150
            if video and need_ocr and (cfg["ocr"]["with_speech"] or not talking):
                rate = "1/4" if talking else "1/2"  # captions change all the time; names stay longer
                subprocess.run(["ffmpeg", "-loglevel", "error", "-i", video, "-vf", f"fps={rate},mpdecimate,scale=540:-2",
                                "-fps_mode", "vfr", f"{tmp}/f%03d.png"], check=False)
                lines = ocr_images(sorted(glob.glob(f"{tmp}/f*.png")))
                if talking:
                    lines = not_spoken(lines, speech)
                body.append("## on-screen text (OCR)\n" + "\n".join(lines))
        open(f"{work}/texts/{vid}.txt", "w", encoding="utf-8").write("\n".join(head) + "\n\n" + "\n\n".join(body) + "\n")
        save_state(vid, DONE)
        return f"ok {vid}"
    except Exception as e:  # noqa: BLE001
        save_state(vid, f"error: {type(e).__name__}: {str(e)[:200]}")
        return f"ERROR {vid} {e}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


collections = {c["name"]: c for c in json.load(open(f"{work}/collections.json"))["collections"]}
pending = json.load(open(f"{work}/pending.json")) if os.path.exists(f"{work}/pending.json") and not redo else None
order = wanted or (list(pending) if pending is not None else list(collections))
unknown = [name for name in order if name not in collections]
if unknown:
    sys.exit(f"Unknown collections: {unknown}. Yours are: {list(collections)}")


def is_done(vid):
    value = state.get(vid, "")
    return value == DONE if redo else value.startswith("ok")


failed = 0
try:
    for name in order:
        col = collections[name]
        items = json.load(open(f"{work}/items/{col['collectionId']}.json"))
        if pending is not None:
            ids = set(pending.get(name, []))
            items = [it for it in items if it["id"] in ids]
        todo = [it for it in items if not is_done(it["id"])]
        if limit:
            todo = todo[:limit]
        print(f"== {name}: {len(todo)} to do", flush=True)
        with ThreadPoolExecutor(3) as ex:
            for i, r in enumerate(ex.map(lambda it: process(it, name), todo), 1):
                failed += r.startswith("ERROR")
                print(f"[{name} {i}/{len(todo)}] {r}", flush=True)
finally:
    remove_cookies()
print(f"DONE, {failed} failed", flush=True)
