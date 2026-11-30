"""Bundle the extracted texts of one collection into a single compact file to read.

Usage: python3 -I compile.py <vault> "<collection>" <output.md> [draft.md] [--short]

Only includes pending videos (pending.json) and skips ids already written in the draft.
--short trims speech and OCR harder: use it for big "inspiration" collections.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I mode does not add the script dir
from common import load_config

args = [a for a in sys.argv[1:] if a != "--short"]
short = "--short" in sys.argv
cfg = load_config(args[0])
name, out_path = args[1], args[2]
draft = args[3] if len(args) > 3 else None
work = cfg["work_dir"]
voice_max, ocr_max = (300, 150) if short else (1500, 900)

seen = set()
if draft and os.path.exists(draft):
    seen = {line.split(" ", 1)[0] for line in open(draft, encoding="utf-8") if line[:1].isdigit()}
cols = {c["name"]: c for c in json.load(open(f"{work}/collections.json"))["collections"]}
items = json.load(open(f"{work}/items/{cols[name]['collectionId']}.json"))
if os.path.exists(f"{work}/pending.json"):
    new = set(json.load(open(f"{work}/pending.json")).get(name, []))
    items = [it for it in items if it["id"] in new]
state = json.load(open(f"{work}/state.json")) if os.path.exists(f"{work}/state.json") else {}


def cut(t, n):
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= n else t[:n] + " […]"


out, missing = [], []
for it in items:
    vid = it["id"]
    if vid in seen:
        continue
    p = f"{work}/texts/{vid}.txt"
    if not os.path.exists(p):
        missing.append(f"{vid} {state.get(vid, 'pending')}")
        continue
    head, _, body = open(p, encoding="utf-8").read().partition("\n\n")
    meta = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
    speech = ocr = ""
    for sec in re.split(r"^## ", body, flags=re.M):
        if sec.startswith("speech"):
            speech = sec.split("\n", 1)[1] if "\n" in sec else ""
        elif sec.startswith("text in the photos") or sec.startswith("on-screen text"):
            ocr = " | ".join(line for line in sec.split("\n")[1:] if line.strip())
    out.append("\n".join([
        f"### {vid} · {meta.get('author')} · {meta.get('duration')}" + (" · CAROUSEL" if "type" in meta else ""),
        f"desc: {cut(meta.get('description', ''), 220 if short else 500)}",
        f"speech: {cut(speech, voice_max)}",
        f"screen: {cut(ocr, ocr_max)}",
    ]))
open(out_path, "w", encoding="utf-8").write(
    f"# {name}: {len(out)} with text, {len(missing)} without\n\n" + "\n\n".join(out) +
    "\n\n## without text (failed downloads are retried next time)\n" + "\n".join(missing) + "\n")
print(len(out), "with text;", len(missing), "without;", os.path.getsize(out_path) // 1000, "KB")
