"""Write archive notes and resolve video links.

Usage:
  python3 -I archive.py add <vault> <draft.md> "<Archive note title>" ["intro line"]
      Adds the draft's videos to <vault>/<archive_folder>/<title>.md, on top of their section
      (newest first). Creates the note or the section if missing. Skips videos already there.
  python3 -I archive.py links <vault> <note.md> [...]
      Replaces every (v:ID) with the full TikTok URL of that video, in place.

Draft line format (one per video):
  <id> | <author> | <Section> | <short title> | <one sentence about the video> || <what was distilled, or ->
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I mode does not add the script dir
from common import load_config, video_url


def authors(cfg):
    out = {}
    for f in glob.glob(f"{cfg['work_dir']}/items/*.json"):
        for it in json.load(open(f)):
            out[it["id"]] = (it.get("author") or {}).get("uniqueId", "")
    return out


def read_draft(path):
    rows = []
    for line in open(path, encoding="utf-8"):
        if not line[:1].isdigit():
            continue
        parts = [x.strip() for x in line.split("||")[0].split(" | ")]
        vid, author, section, title, sentence = (parts + [""] * 5)[:5]
        rows.append(dict(id=vid, author=author, section=section, title=title, sentence=sentence))
    return rows


def line_for(au, r):
    title = r["title"].replace("[", "(").replace("]", ")")
    return f"- [{title} · @{au.get(r['id']) or r['author']}]({video_url(au.get(r['id']) or r['author'], r['id'])}) — {r['sentence']}"


def add(cfg, draft, title, intro=""):
    au = authors(cfg)
    folder = os.path.join(cfg["vault"], cfg["archive_folder"])
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{title}.md")
    lines = open(path, encoding="utf-8").read().rstrip("\n").split("\n") if os.path.exists(path) else \
        [f"# {title}"] + (["", intro] if intro else [])
    text = "\n".join(lines)
    new = [r for r in read_draft(draft) if f"/video/{r['id']}" not in text]
    for r in new:  # missing sections are created in draft order
        if f"## {r['section']}" not in lines:
            lines += ["", f"## {r['section']}"]
    for r in reversed(new):  # inserted right under the heading, so the draft order is kept
        head = f"## {r['section']}"
        lines.insert(lines.index(head) + 1, line_for(au, r))
    open(path, "w", encoding="utf-8").write("\n".join(lines).rstrip() + "\n")
    print(path, len(new), "videos added")


def links(cfg, notes):
    au = authors(cfg)
    for p in notes:
        t = open(p, encoding="utf-8").read()
        unknown = [v for v in re.findall(r"\(v:(\d+)\)", t) if v not in au]
        if unknown:
            sys.exit(f"{p}: unknown ids {unknown}")
        open(p, "w", encoding="utf-8").write(re.sub(r"\(v:(\d+)\)", lambda m: f"({video_url(au[m.group(1)], m.group(1))})", t))
        print(p, t.count("(v:"), "links resolved")


if __name__ == "__main__":
    mode, vault = sys.argv[1], sys.argv[2]
    cfg = load_config(vault)
    if mode == "add":
        add(cfg, sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else "")
    elif mode == "links":
        links(cfg, sys.argv[3:])
    else:
        sys.exit(__doc__)
