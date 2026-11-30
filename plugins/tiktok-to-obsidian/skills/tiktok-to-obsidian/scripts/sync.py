"""List your TikTok collections and their videos, and work out which videos are new.

Usage: run.sh sync.py <vault>

Writes to the work dir:
  collections.json   your collections (id, name, total)
  items/<id>.json    the videos of each collection (raw API response)
  pending.json       {collection: [video ids]} not yet present in any note of the archive folder

"New" means: the video URL does not appear in any note of <vault>/<archive_folder>/. There is no other state.

Why the API: TikTok's official data export lists your favorites and the names of your collections,
but not which video is in which collection.
"""
import glob
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I mode does not add the script dir
from common import browser_cookies, load_config, tiktok_session

cfg = load_config(sys.argv[1])
work = cfg["work_dir"]
os.makedirs(f"{work}/items", exist_ok=True)

s = tiktok_session(browser_cookies(cfg))
info = s.get("https://www.tiktok.com/passport/web/account/info/?aid=1988").json().get("data", {})
sec_uid = info.get("sec_user_id")
if not sec_uid:
    sys.exit(f"No TikTok session found in {cfg['browser']}. Open tiktok.com in that browser, log in, and retry.")


def get_json(url, params):
    for _ in range(3):
        r = s.get(url, params=params)
        if r.text:
            return r.json()
        time.sleep(3)
    return {}


collections, cursor = [], 0
while True:
    d = get_json("https://www.tiktok.com/api/user/collection_list/",
                 {"aid": 1988, "count": 30, "cursor": cursor, "secUid": sec_uid})
    for c in d.get("collectionList") or []:
        collections.append({"collectionId": c["collectionId"], "name": c["name"], "total": int(c.get("total") or 0)})
    if not d.get("hasMore"):
        break
    cursor = d.get("cursor")
    time.sleep(1)
json.dump({"collections": collections}, open(f"{work}/collections.json", "w"), ensure_ascii=False, indent=1)

done = set()
for note in glob.glob(os.path.join(cfg["vault"], cfg["archive_folder"], "*.md")):
    done |= set(re.findall(r"/video/(\d+)", open(note, encoding="utf-8").read()))

pending = {}
for col in collections:
    items, cursor = [], 0
    while True:
        d = get_json("https://www.tiktok.com/api/collection/item_list/",
                     {"aid": 1988, "count": 30, "cursor": cursor, "collectionId": col["collectionId"], "sourceType": 113})
        items += d.get("itemList") or []
        if not d.get("hasMore"):
            break
        cursor = d.get("cursor")
        time.sleep(1)
    json.dump(items, open(f"{work}/items/{col['collectionId']}.json", "w"), ensure_ascii=False)
    new = [it["id"] for it in items if it["id"] not in done]
    if new:
        pending[col["name"]] = new
    mapped = "" if col["name"] in cfg["collections"] else "  (not in config yet)"
    print(f"{col['name']}: {len(items)} videos, {len(new)} new{mapped}", flush=True)
    time.sleep(1)

json.dump(pending, open(f"{work}/pending.json", "w"), ensure_ascii=False, indent=1)
print("TOTAL new:", sum(map(len, pending.values())), "in", len(pending), "collections")
