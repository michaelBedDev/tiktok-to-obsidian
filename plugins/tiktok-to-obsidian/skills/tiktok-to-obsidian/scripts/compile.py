"""Bundle the extracted texts of one collection into compact files to read.

Usage: python3 -I compile.py <vault> "<collection>" <output.md> [draft.md] [--short] [--all]

Nothing is cut: a big collection is split into <output.md>, <output>-2.md, <output>-3.md… and the script
prints how many there are. Read them all.
Only includes pending videos (pending.json) and skips ids already written in the draft.
--all includes the whole collection, also what is already in the archive (after extract.py --redo).
--short trims speech and on-screen text: only for big "inspiration" collections.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I mode does not add the script dir
from common import load_config, place

PART = 60_000  # characters per file, small enough to read in one go

args = [a for a in sys.argv[1:] if a not in ("--short", "--all")]
short, everything = "--short" in sys.argv, "--all" in sys.argv
cfg = load_config(args[0])
name, out_path = args[1], args[2]
draft = args[3] if len(args) > 3 else None
work = cfg["work_dir"]

seen = set()
if draft and os.path.exists(draft):
    seen = {line.split(" ", 1)[0] for line in open(draft, encoding="utf-8") if line[:1].isdigit()}
cols = {c["name"]: c for c in json.load(open(f"{work}/collections.json"))["collections"]}
if name not in cols:
    sys.exit(f"Unknown collection: {name}. Yours are: {list(cols)}")
items = json.load(open(f"{work}/items/{cols[name]['collectionId']}.json"))
if os.path.exists(f"{work}/pending.json") and not everything:
    new = set(json.load(open(f"{work}/pending.json")).get(name, []))
    items = [it for it in items if it["id"] in new]
state = json.load(open(f"{work}/state.json")) if os.path.exists(f"{work}/state.json") else {}


def tidy(t, limit):
    t = re.sub(r"\s+", " ", t).strip()
    return t if not short or len(t) <= limit else t[:limit] + " […]"


out, missing = [], []
for it in items:
    vid = it["id"]
    if vid in seen:
        continue
    p = f"{work}/texts/{vid}.txt"
    if not os.path.exists(p):
        missing.append(f"{vid} {state.get(vid, 'pending')}")
        continue
    speech = screen = ""
    for sec in re.split(r"^## ", open(p, encoding="utf-8").read(), flags=re.M):
        title, _, text = sec.partition("\n")
        if title.startswith("speech"):
            speech = text
        elif title.startswith(("text in the photos", "on-screen text")):
            screen = " | ".join(line for line in text.split("\n") if line.strip())
    author = (it.get("author") or {}).get("uniqueId", "")
    duration = (it.get("video") or {}).get("duration") or 0
    lines = [f"### {vid} · @{author} · {duration}s" + (" · CAROUSEL" if it.get("imagePost") else ""),
             f"desc: {tidy(it.get('desc') or '', 220)}"]
    if place(it):
        lines.append(f"place: {place(it)}")
    lines += [f"speech: {tidy(speech, 300)}", f"screen: {tidy(screen, 150)}"]
    out.append("\n".join(lines))

parts = [[]]
for entry in out:
    if parts[-1] and sum(map(len, parts[-1])) + len(entry) > PART:
        parts.append([])
    parts[-1].append(entry)

base, ext = os.path.splitext(out_path)
n = 2
while os.path.exists(f"{base}-{n}{ext}"):  # parts of an earlier, longer run
    os.remove(f"{base}-{n}{ext}")
    n += 1
for n, part in enumerate(parts, 1):
    text = f"# {name}, part {n} of {len(parts)}\n\n" + "\n\n".join(part) + "\n"
    if n == len(parts) and missing:
        text += "\n## without text (failed downloads are retried next time)\n" + "\n".join(missing) + "\n"
    open(out_path if n == 1 else f"{base}-{n}{ext}", "w", encoding="utf-8").write(text)
print(f"{len(out)} with text; {len(missing)} without; {len(parts)} file(s) to read, {sum(map(len, out)) // 1000} KB")
