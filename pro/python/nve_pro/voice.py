"""Cloned voices (Claude Code on the computer only): learn a voice from a short recording, then speak any text
with it, for a voice-over from a script or to redo a sentence that came out wrong.

Engine: VieNeu-TTS v3 Turbo (https://github.com/pnnbao97/VieNeu-TTS, Apache-2.0 code and weights), CPU / ONNX.
It lives in its own venv (~/.nve/tts-venv, pip-installed on first use; the model comes from Hugging Face) so its
dependencies never touch nve's; `tts_worker.py` runs there.

Voices live in the workspace (they are the user's, never in the install folder):
    custom/voices/_new/          the last clone, until the user names it (`save`)
    custom/voices/<slug>/        voice.json (speaker embedding + reference codes), ref.wav (the clip used),
                                 sample.wav (a test sentence), meta.json ({"name", "created", "source"})
`say` writes <project>/voice/<id>.wav and a word transcript at analysis/transcripts/<id>.json whose text is the
script itself (timings from the transcribe chain, aligned with difflib), ready for tracks.audio kind "voice".
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

from nve.paths import NveError
from nve.util import dump_json, duration, log, retry_once, run

VIENEU = "vieneu==3.8.4"
VENV = Path.home() / ".nve" / "tts-venv"
WORKER = Path(__file__).with_name("tts_worker.py")
NEW = "_new"
MIN_REF, MAX_REF = 3.0, 15.0   # seconds of the user's voice to learn from (the engine keeps up to 8 s)
SAMPLE_TEXT = "Xin chào, đây là giọng nói được tạo lại từ đoạn ghi âm của bạn. Bạn nghe thử xem có giống không nhé."


# ---------- engine ----------

def _venv_python() -> Path:
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def engine_ready() -> bool:
    py = _venv_python()
    return py.exists() and subprocess.run([str(py), "-c", "import vieneu"], capture_output=True).returncode == 0


def ensure_engine() -> Path:
    """The TTS venv with VieNeu-TTS; installs it the first time (a few minutes, ~800 MB)."""
    if engine_ready():
        return _venv_python()
    if os.environ.get("NVE_NO_PIP") == "1":
        raise NveError("The voice engine is not installed (NVE_NO_PIP=1).")
    log("installing the voice engine (first time only, a few minutes)")
    if not _venv_python().exists():
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True, capture_output=True)
    py = str(_venv_python())

    def pip():
        r = subprocess.run([py, "-m", "pip", "install", "-q", "--upgrade", "pip", VIENEU], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or r.stdout or "pip failed").strip()[-300:])
    try:
        retry_once(pip, "pip install vieneu")
    except RuntimeError as e:
        raise NveError(f"The voice engine could not be installed: {str(e).splitlines()[-1][:200]}") from e
    return _venv_python()


def _worker(req: dict) -> dict:
    py = ensure_engine()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(req, f, ensure_ascii=False)
    try:
        def go():
            r = subprocess.run([str(py), "-I", str(WORKER), f.name], capture_output=True, text=True, timeout=1800)
            lines = [ln for ln in (r.stdout or "").splitlines() if ln.startswith("{")]
            if r.returncode != 0 or not lines:
                raise RuntimeError((r.stderr or "voice engine failed").strip()[-300:])
            return json.loads(lines[-1])
        res = retry_once(go, "voice engine")   # the first run downloads the model
    except RuntimeError as e:
        raise NveError(f"The voice engine failed: {str(e).splitlines()[-1][:200]}") from e
    finally:
        os.unlink(f.name)
    if not res.get("ok"):
        raise NveError(f"The voice engine failed: {res.get('error')}")
    return res


# ---------- voices ----------

def slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", name.replace("đ", "d").replace("Đ", "D"))
    s = re.sub(r"[^a-z0-9]+", "-", "".join(c for c in s if not unicodedata.combining(c)).lower()).strip("-")
    return s or "voice"


def _root(ws: Path) -> Path:
    return ws / "custom" / "voices"


def find(ws: Path, name: str) -> Path:
    d = _root(ws) / (NEW if name == NEW else slug(name))
    if not (d / "voice.json").exists():
        have = [v["name"] for v in list_voices(ws)["voices"]]
        raise NveError(f"No saved voice '{name}'. Saved voices: {', '.join(have) or 'none'}.")
    return d


def list_voices(ws: Path) -> dict:
    out = []
    root = _root(ws)
    for d in sorted(root.iterdir()) if root.is_dir() else []:
        if d.name == NEW or not (d / "voice.json").exists():
            continue
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8")) if (d / "meta.json").exists() else {}
        out.append({"name": meta.get("name", d.name), "id": d.name, "created": meta.get("created"),
                    "sample": str(d / "sample.wav") if (d / "sample.wav").exists() else None})
    pending = (root / NEW / "voice.json").exists()
    return {"voices": out, "unsaved_clone": pending}


def _extract(src: Path, dst: Path, start: float | None, length: float | None) -> float:
    if not src.exists():
        raise NveError(f"File not found: {src}")
    cmd = ["ffmpeg", "-v", "error", "-y"]
    if start:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", str(src), "-t", f"{min(length or MAX_REF, MAX_REF):.3f}", "-vn", "-ac", "1", "-ar", "48000",
            "-c:a", "pcm_s16le", str(dst)]
    try:
        run(cmd)
    except Exception as e:  # noqa: BLE001
        raise NveError(f"Could not read the sound of {src.name}: it may have no audio.") from e
    d = duration(dst)
    if d < MIN_REF:
        raise NveError(f"Only {d:.1f}s of sound: the voice needs at least {MIN_REF:.0f} seconds of clear speech.")
    return d


def clone(ws: Path, src: str, start: float | None = None, length: float | None = None) -> dict:
    """Learn a voice from an audio or video file; it stays unsaved (`_new`) until `save` gives it a name."""
    d = _root(ws) / NEW
    if d.exists():
        shutil.rmtree(d)   # only the previous unsaved clone
    d.mkdir(parents=True)
    used = _extract(Path(src).expanduser(), d / "ref.wav", start, length)
    _worker({"action": "enroll", "ref": str(d / "ref.wav"), "out": str(d / "voice.json")})
    _worker({"action": "say", "voice": str(d / "voice.json"), "text": SAMPLE_TEXT, "out": str(d / "sample.wav")})
    dump_json(d / "meta.json", {"name": None, "created": time.strftime("%Y-%m-%d"), "source": Path(src).name})
    return {"ok": True, "seconds_used": round(min(used, 8.0), 1), "sample": str(d / "sample.wav"),
            "next": "Let the user listen to the sample, then ask what name to save the voice under: nve voice save <name>."}


def save(ws: Path, name: str, replace: bool = False) -> dict:
    src = _root(ws) / NEW
    if not (src / "voice.json").exists():
        raise NveError("There is no new voice to save: clone one first.")
    name = name.strip()
    if not name or name == NEW:
        raise NveError("Give the voice a name.")
    dst = _root(ws) / slug(name)
    if dst.exists():
        if not replace:
            return {"ok": False, "reason": "exists", "name": name,
                    "next": "Ask the user: replace the saved voice with this name, or pick another name (--replace)."}
        shutil.rmtree(dst)
    meta = json.loads((src / "meta.json").read_text(encoding="utf-8"))
    meta["name"] = name
    dump_json(src / "meta.json", meta)
    src.rename(dst)
    return {"ok": True, "name": name, "id": dst.name}


# ---------- speech ----------

def _key(t: str) -> str:
    return re.sub(r"[^\w]", "", unicodedata.normalize("NFC", t).lower())


def align_script(script: str, heard: list[dict], total: float) -> list[dict]:
    """Word timings for the script's own words: matched words take the heard timing; the others share the gap
    between their matched neighbours."""
    toks = [t for t in script.split() if _key(t)]
    keys = [_key(w["text"]) for w in heard]
    times: list[tuple[float, float] | None] = [None] * len(toks)
    for blk in SequenceMatcher(None, [_key(t) for t in toks], keys, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            w = heard[blk.b + k]
            times[blk.a + k] = (w["start"], w["end"])
    i = 0
    while i < len(toks):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(toks) and times[j] is None:
            j += 1
        a = times[i - 1][1] if i > 0 else 0.0
        b = times[j][0] if j < len(toks) else total
        step = max(b - a, 0.05 * (j - i)) / (j - i)
        for k in range(i, j):
            times[k] = (a + (k - i) * step, a + (k - i + 1) * step)
        i = j
    return [{"type": "word", "text": t, "start": round(s, 3), "end": round(max(e, s + 0.05), 3)}
            for t, (s, e) in zip(toks, times)]


def _loudnorm(wav: Path) -> None:
    """Same level as the cut's own sound (-14 LUFS): the compose engines mix clips as they are."""
    tmp = wav.with_suffix(".norm.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
         "-c:a", "pcm_s16le", str(tmp)])
    os.replace(tmp, wav)


def _next_id(prj_path: Path) -> str:
    n = 1
    while (prj_path / "voice" / f"vo{n}.wav").exists():
        n += 1
    return f"vo{n}"


def say(ws: Path, voice: str, text: str, prj=None, ctx=None, vid: str | None = None, out: str | None = None,
        language: str = "vi") -> dict:
    """Speak `text` with a saved voice. With a project: <project>/voice/<id>.wav + its word transcript and the
    tracks.audio entry to add; without: just the wav at `out`."""
    text = " ".join(text.split())
    if not text:
        raise NveError("Nothing to say: the text is empty.")
    vdir = find(ws, voice)
    if prj is None:
        dst = Path(out or f"{slug(voice)}-{int(time.time())}.wav").expanduser().resolve()
        dst.parent.mkdir(parents=True, exist_ok=True)
        _worker({"action": "say", "voice": str(vdir / "voice.json"), "text": text, "out": str(dst)})
        return {"ok": True, "out": str(dst), "duration": round(duration(dst), 2)}
    vid = vid or _next_id(prj.path)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", vid):
        raise NveError("The id may only use letters, digits, - and _.")
    wav = prj.path / "voice" / f"{vid}.wav"
    wav.parent.mkdir(parents=True, exist_ok=True)
    _worker({"action": "say", "voice": str(vdir / "voice.json"), "text": text, "out": str(wav)})
    _loudnorm(wav)
    total = duration(wav)
    tr_rel = f"analysis/transcripts/{vid}.json"
    tr = prj.path / tr_rel
    tr.parent.mkdir(parents=True, exist_ok=True)
    heard: list[dict] = []
    if ctx is not None:
        from nve.engines import run_capability
        from nve.timeline import load_raw_words
        tmp = prj.path / "work" / f"{vid}.heard.json"
        try:
            run_capability("transcribe", {"src": str(wav), "out": str(tmp), "work": str(prj.path / "work"),
                                          "language": language}, ctx)
            heard = load_raw_words(tmp)
        except NveError as e:
            log(f"timing the voice-over by ear failed ({e}); spreading the words evenly")
    words = align_script(text, heard, total)
    dump_json(tr, {"engine": "vieneu+" + ("aligned" if heard else "even"), "language_code": language, "text": text,
                   "voice": voice, "words": words})
    return {"ok": True, "id": vid, "asset": f"voice/{vid}.wav", "transcript": tr_rel, "duration": round(total, 2),
            "timed_by_ear": bool(heard),
            "track": {"kind": "voice", "asset": f"voice/{vid}.wav", "transcript": tr_rel, "at": 0, "volume": 1}}
