"""Offline tests with made-up videos: no TikTok account, no network.

Run: uv run --no-project --python 3.13 --with pytest pytest tests
"""
import json
import pathlib
import runpy
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).parents[1]
SCRIPTS = ROOT / "plugins/tiktok-to-obsidian/skills/tiktok-to-obsidian/scripts"
sys.path.insert(0, str(SCRIPTS))
import common  # noqa: E402

LONG_SPEECH = "blah " * 600 + "the ramen shop closes on Tuesdays"


def video(vid, **extra):
    return {"id": vid, "desc": f"video {vid}", "author": {"uniqueId": "someone"}, "video": {"duration": 60}, **extra}


@pytest.fixture
def vault(tmp_path):
    vault, work = tmp_path / "vault", tmp_path / "work"
    (vault / ".tiktok-to-obsidian").mkdir(parents=True)
    (work / "items").mkdir(parents=True)
    (work / "texts").mkdir()
    (vault / ".tiktok-to-obsidian/config.json").write_text(json.dumps({"work_dir": str(work)}))
    (work / "collections.json").write_text(json.dumps({"collections": [{"collectionId": "9", "name": "Japan"}]}))
    items = [video("101", poi={"name": "Kyoto", "address": "Japan", "city": ""}), video("102"), video("103")]
    (work / "items/9.json").write_text(json.dumps(items))
    (work / "pending.json").write_text(json.dumps({"Japan": ["101", "103"]}))
    (work / "texts/101.txt").write_text(
        f"id: 101\n\n## speech [TikTok subtitles (eng-US)]\n{LONG_SPEECH}\n\n## on-screen text (OCR)\nOdoridako\n800 yen\n")
    (work / "texts/102.txt").write_text("id: 102\n\n## speech [no speech]\n(none)\n")
    return vault


def run(script, *args):
    r = subprocess.run([sys.executable, "-I", str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


# ---------- compile ----------
def test_long_speech_reaches_the_reader_whole(vault, tmp_path):
    out = tmp_path / "japan.md"
    run("compile.py", vault, "Japan", out)
    text = out.read_text()
    assert "closes on Tuesdays" in text and "[…]" not in text
    assert "screen: Odoridako | 800 yen" in text


def test_the_tagged_place_reaches_the_reader(vault, tmp_path):
    out = tmp_path / "japan.md"
    run("compile.py", vault, "Japan", out)
    assert "place: Kyoto, Japan" in out.read_text()


def test_only_pending_videos_unless_all(vault, tmp_path):
    out = tmp_path / "japan.md"
    run("compile.py", vault, "Japan", out)
    assert "### 102" not in out.read_text() and "103 pending" in out.read_text()
    run("compile.py", vault, "Japan", out, "--all")
    assert "### 102" in out.read_text()


def test_a_big_collection_is_split_and_nothing_is_lost(vault, tmp_path):
    work = tmp_path / "work"
    ids = [str(1000 + n) for n in range(60)]
    (work / "items/9.json").write_text(json.dumps([video(i) for i in ids]))
    for i in ids:
        (work / f"texts/{i}.txt").write_text(f"id: {i}\n\n## speech [x]\n{LONG_SPEECH}\n")
    out = tmp_path / "japan.md"
    run("compile.py", vault, "Japan", out, "--all")
    parts = sorted(tmp_path.glob("japan*.md"))
    text = "".join(p.read_text() for p in parts)
    assert len(parts) > 1 and all(f"### {i} " in text for i in ids)
    assert text.count("closes on Tuesdays") == 60
    run("compile.py", vault, "Japan", out)  # a shorter run leaves no old parts behind
    assert len(list(tmp_path.glob("japan*.md"))) == 1


# ---------- archive ----------
def test_archive_adds_once_and_resolves_links(vault, tmp_path):
    draft = tmp_path / "draft.md"
    draft.write_text("101 | someone | Food | Octopus | Where to eat it. || Places\n")
    run("archive.py", "add", vault, draft, "TikTok Japan", "Intro.")
    run("archive.py", "add", vault, draft, "TikTok Japan")
    note = (vault / "TikTok/TikTok Japan.md").read_text()
    assert note.count("https://www.tiktok.com/@someone/video/101") == 1 and "## Food" in note
    tips = vault / "Tips.md"
    tips.write_text("- Octopus · [video](v:101)\n")
    run("archive.py", "links", vault, tips)
    assert "(https://www.tiktok.com/@someone/video/101)" in tips.read_text()


# ---------- sync ----------
class FakeTikTok:
    """Answers like TikTok's web: one collection of two videos in two pages."""

    def __init__(self, broken=False):
        self.broken = broken

    def get(self, url, params=None):
        if "account/info" in url:
            return self.answer({"data": {"sec_user_id": "me"}})
        if "collection_list" in url:
            return self.answer({"statusCode": 0, "collectionList": [{"collectionId": "9", "name": "Japan", "total": "3"}]})
        if params["cursor"] == 0:
            return self.answer({"statusCode": 0, "itemList": [video("101")], "hasMore": True, "cursor": 30})
        return self.answer(None if self.broken else {"statusCode": 0, "itemList": [video("102")]})

    @staticmethod
    def answer(data):
        class Answer:
            status_code = 200
            text = "" if data is None else json.dumps(data)

            def json(self):
                return json.loads(self.text)
        return Answer()


def sync(monkeypatch, vault, tiktok):
    monkeypatch.setattr(common, "browser_cookies", lambda cfg: [])
    monkeypatch.setattr(common, "tiktok_session", lambda jar: tiktok)
    monkeypatch.setattr("time.sleep", lambda s: None)
    monkeypatch.setattr(sys, "argv", ["sync.py", str(vault)])
    runpy.run_path(str(SCRIPTS / "sync.py"), run_name="__main__")


def test_sync_lists_only_what_is_not_in_the_archive(monkeypatch, vault, tmp_path, capsys):
    (vault / "TikTok").mkdir()
    (vault / "TikTok/TikTok Japan.md").write_text("- [x](https://www.tiktok.com/@someone/video/101)\n")
    sync(monkeypatch, vault, FakeTikTok())
    assert json.loads((tmp_path / "work/pending.json").read_text()) == {"Japan": ["102"]}
    assert "Japan: 2 videos, 1 new, 1 no longer listed by TikTok" in capsys.readouterr().out


def test_sync_stops_if_tiktok_does_not_answer(monkeypatch, vault, tmp_path):
    before = (tmp_path / "work/pending.json").read_text()
    with pytest.raises(SystemExit, match="did not answer"):
        sync(monkeypatch, vault, FakeTikTok(broken=True))
    assert (tmp_path / "work/pending.json").read_text() == before


def test_sync_explains_that_loose_favorites_are_not_read(monkeypatch, vault):
    tiktok = FakeTikTok()
    monkeypatch.setattr(tiktok, "get", lambda url, params=None: tiktok.answer(
        {"data": {"sec_user_id": "me"}} if "account/info" in url else {"statusCode": 0}))
    with pytest.raises(SystemExit, match="no collections"):
        sync(monkeypatch, vault, tiktok)


# ---------- release ----------
def test_the_version_is_the_same_everywhere():
    plugin = json.loads((ROOT / "plugins/tiktok-to-obsidian/.claude-plugin/plugin.json").read_text())["version"]
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())["plugins"][0]["version"]
    assert plugin == market
    assert f"\n## {plugin} " in (ROOT / "CHANGELOG.md").read_text()


# ---------- text ----------
def test_captions_that_repeat_the_speech_are_dropped():
    speech = "The best takoyaki in Osaka is here and it is really cheap"
    lines = ["the best takoyakl in Osaka", "Odoridako", "800 yen", "really cheap"]
    assert common.not_spoken(lines, speech) == ["Odoridako", "800 yen"]


def test_captions_with_glued_words_or_lost_accents_are_dropped():
    speech = "Fue muy buena elección y en total son 5 centímetros"
    lines = ["fuemuybuenaeleccion", "5centimetros", "NAKAYAMA", "1.650 yen"]
    assert common.not_spoken(lines, speech) == ["NAKAYAMA", "1.650 yen"]


def test_original_subtitles_go_before_machine_translations():
    infos = [{"LanguageCodeName": "eng-US", "Source": "MT"}, {"LanguageCodeName": "spa-ES", "Source": "ASR"}]
    assert common.original_first(infos)[0]["LanguageCodeName"] == "spa-ES"


def test_subtitles_in_both_formats():
    assert common.subtitles_to_text("WEBVTT\n\n00:01 --> 00:02\nhello\nhello\nthere") == "hello there"
    assert common.subtitles_to_text('{"utterances": [{"text": "hello"}, {"text": "there"}]}') == "hello there"
