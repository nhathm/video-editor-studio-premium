"""Tests for the Pro-only features (pro/python/nve_pro). Run: cd core && ../.venv/bin/python -m pytest -q ../pro/tests"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "core"), str(ROOT / "pro" / "python"), str(ROOT / "core" / "tests")]

from nve.paths import NveError  # noqa: E402
from test_core import _ff, _taste_sb, synth  # noqa: E402,F401  (shared helpers and the synthetic clips fixture)


def test_ref_analyze_and_clean(synth, tmp_path, monkeypatch):
    from nve import project
    from nve_pro import ref
    prj = project.create(tmp_path, [], name="mau")
    res = ref.analyze(prj, str(synth / "cuts.mp4"))
    assert res["id"] == "r1" and res["pace"]["shots"] == 5 and res["aspect"] == "9:16"
    assert {Path(s).name for s in res["sheets"]} >= {"overview.jpg", "shots_1.jpg", "strip_1.jpg"}
    assert all(prj.p(s).exists() for s in res["sheets"])
    out = ref.clean(prj)
    assert out["removed"] == ["r1"] and not prj.p("reference", "r1").exists()
    kept = json.loads(prj.p("analysis", "ref_r1.json").read_text())
    assert kept["cleaned"] and kept["sheets"] == [] and len(kept["shots"]) == 5
    assert ref.analyze(prj, str(synth / "flash.mp4"))["id"] == "r2"


def test_download_never_uses_cookies_and_explains_blocks(tmp_path, monkeypatch):
    from nve import download
    from nve import util
    calls = []

    def fake_run(cmd, **kw):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 1, "", "ERROR: [youtube] x: Sign in to confirm you're not a bot")
    monkeypatch.setattr(download, "run", fake_run)
    monkeypatch.setattr(download, "ytdlp_cmd", lambda: ["yt-dlp"])
    with pytest.raises(NveError, match="never uses the user's accounts"):
        download.fetch("https://www.youtube.com/shorts/abc", tmp_path)
    assert len(calls) == 2  # retried exactly once
    assert "--no-cookies" in calls[0] and not any("cookies-from-browser" in c for c in calls[0])
    assert download.is_url("https://fb.com/reel/1") and not download.is_url("/tmp/a.mp4")


def test_shots_fade_in_joins_first_shot(synth, tmp_path):
    from nve.analyze import shots as S
    out = tmp_path / "fadein.mp4"
    _ff("-f", "lavfi", "-i", "color=c=black:s=160x284:r=30:d=0.3", "-f", "lavfi", "-i", "testsrc2=s=160x284:r=30:d=2",
        "-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]", "-pix_fmt", "yuv420p", out)
    sh = S.shots_of(str(out), 30)
    assert len(sh) == 1 and sh[0]["fade_in"] and sh[0]["start"] == 0.0



DNA = {"schema": "nve.style_dna/2", "refs": ["r1"], "name": "Warm podcast bold", "summary": "warm dark room, big condensed titles",
       "fits": ["talking head"],
       "style": {"type": {"title": {"nve_font": "Anton", "case": "upper", "keyword_color": "#E53935"}},
                 "sound": {"music_mood": "warm, mellow", "sfx_density": "light"}},
       "signature_moves": [{"name": "wall of past videos", "what": "grid of thumbnails zooming in", "nve": "core:media.wall"}],
       "apply": {"output": {"speed": 1.1}, "style": {"font": {"title": "Anton", "caption": "Anton"}, "palette": {"accent": "#FFD400"}},
                 "music": {"mood": "warm", "volume": 0.1, "pick_from": ["lib:bgm/inspired"]}, "limits": {"stamps_per_min": 8}},
       "missing": ["captions without a pill"]}


def test_style_save_list_apply_keeps_taste(tmp_path):
    from nve import project, taste
    from nve_pro import styles
    ws = tmp_path
    prj = project.create(ws, [], name="dna")
    (prj.p("analysis") / "style_dna.json").write_text(json.dumps(DNA))
    saved = styles.save(prj, ws)
    assert saved["path"] == "custom/styles/warm-podcast-bold/style.json"
    assert [s["name"] for s in styles.list_styles(ws)] == ["Warm podcast bold"]
    target = project.create(ws, [], name="video")
    target.storyboard_path.write_text(json.dumps(_taste_sb()))
    taste.add(ws, "đừng tăng tốc", sets=["output.speed=1.0"])
    res = styles.apply(target, ws, "warm podcast bold")
    sb = json.loads(target.storyboard_path.read_text())
    assert sb["style"]["font"]["title"] == "Anton" and sb["style"]["palette"]["accent"] == "#FFD400"
    assert sb["output"]["speed"] == 1.0                      # the user's taste wins over the style
    assert sb["style_ref"]["name"] == "Warm podcast bold" and res["signature_moves"][0]["nve"] == "core:media.wall"
    assert sum(a["kind"] == "bgm" for a in sb["tracks"]["audio"]) == 1   # the storyboard already had music: kept
    with pytest.raises(NveError, match="No saved style"):
        styles.load(ws, "nope")


def test_style_dna_v1_is_rejected(tmp_path):
    from nve import project
    from nve_pro import ref
    prj = project.create(tmp_path, [], name="old")
    (prj.p("analysis") / "style_dna.json").write_text(json.dumps({"schema": "nve.style_dna/1", "refs": ["r1"]}))
    assert not ref.check(prj)["ok"]


# ── cloned voices (fake engine: the worker is replaced) ──

def test_voice_clone_save_say_flow(tmp_path, monkeypatch):
    from nve import project
    from nve_pro import voice
    calls = []

    def fake_worker(req):
        calls.append(req["action"])
        out = Path(req["out"])
        if req["action"] == "enroll":
            out.write_text(json.dumps({"speaker_emb": [0.1], "codes": [[1]]}))
        else:   # 2 s of silence
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "2", str(out)], check=True)
        return {"ok": True, "out": str(out)}
    monkeypatch.setattr(voice, "_worker", fake_worker)
    rec = tmp_path / "rec.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=6", str(rec)], check=True)
    ws = tmp_path / "ws"
    res = voice.clone(ws, str(rec))
    assert res["ok"] and calls == ["enroll", "say"] and Path(res["sample"]).exists()
    assert voice.list_voices(ws) == {"voices": [], "unsaved_clone": True}
    assert voice.save(ws, "Giọng Rio")["id"] == "giong-rio"
    voice.clone(ws, str(rec))
    assert voice.save(ws, "giọng rio")["reason"] == "exists"
    assert voice.save(ws, "giọng rio", replace=True)["ok"]
    assert [v["name"] for v in voice.list_voices(ws)["voices"]] == ["giọng rio"]
    short = tmp_path / "short.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=1", str(short)], check=True)
    with pytest.raises(NveError, match="at least"):
        voice.clone(ws, str(short))
    with pytest.raises(NveError, match="No saved voice"):
        voice.say(ws, "ai đó", "xin chào")
    prj = project.create(ws, [], name="vo")
    got = voice.say(ws, "Giọng Rio", "Xin chào  các bạn, mình là Rio.", prj=prj)
    assert got["asset"] == "voice/vo1.wav" and got["track"]["transcript"] == "analysis/transcripts/vo1.json"
    tr = json.loads((prj.path / got["transcript"]).read_text())
    assert [w["text"] for w in tr["words"]] == ["Xin", "chào", "các", "bạn,", "mình", "là", "Rio."]
    assert tr["words"][-1]["end"] <= 2.0 + 1e-6 and voice.say(ws, "giong-rio", "Hai.", prj=prj)["id"] == "vo2"


def test_voice_script_said_one_way_shown_another():
    from nve_pro.voice import align_script, caption_words, split_script
    spoken, groups = split_script("Giao lưu {pích cơ bôn|pickleball}, của {câu lạc bộ|CLB} {ờ|} nhé!")
    assert spoken == "Giao lưu pích cơ bôn, của câu lạc bộ ờ nhé!"
    words = caption_words(groups, align_script(spoken, [], 10.0))
    assert [w["text"] for w in words] == ["Giao", "lưu", "pickleball,", "của", "CLB", "nhé!"]
    by = {w["text"]: w for w in words}
    step = 10.0 / 11   # 11 spoken words spread evenly (no timing by ear)
    assert by["pickleball,"]["start"] == pytest.approx(2 * step, abs=1e-3)
    assert by["pickleball,"]["end"] == pytest.approx(5 * step, abs=1e-3)   # spans "pích cơ bôn,"
    assert by["nhé!"]["start"] == pytest.approx(10 * step, abs=1e-3)       # "ờ" said but not shown
    with pytest.raises(NveError, match="Unclosed"):
        split_script("Giao lưu {pích cơ bôn pickleball")


def test_voice_bright_keeps_formants_and_runs(tmp_path):
    from nve_pro import voice
    assert "formant=preserved" in voice.bright_filter(True) and "tempo=1.06" in voice.bright_filter(True)
    assert "asetrate" in voice.bright_filter(False)
    wav = tmp_path / "v.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=2:r=48000", str(wav)], check=True)
    voice.brighten(wav)
    from nve.util import duration
    assert duration(wav) == pytest.approx(2 / 1.06, abs=0.05)


def test_voice_align_script_keeps_script_text():
    from nve_pro.voice import align_script
    heard = [{"text": "xin", "start": 0.0, "end": 0.3}, {"text": "chao", "start": 0.3, "end": 0.6},
             {"text": "các", "start": 0.7, "end": 0.9}, {"text": "bạn", "start": 0.9, "end": 1.2}]
    w = align_script("Xin chào các bạn nhé", heard, 2.0)
    assert [x["text"] for x in w] == ["Xin", "chào", "các", "bạn", "nhé"]
    assert w[0]["start"] == 0.0 and w[2]["start"] == 0.7
    assert 0.3 <= w[1]["start"] < w[1]["end"] <= 0.7   # "chào" heard as "chao": placed in the gap
    assert w[4]["start"] >= 1.2 and w[4]["end"] <= 2.0
