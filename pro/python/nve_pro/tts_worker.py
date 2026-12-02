"""Runs inside the separate TTS venv (~/.nve/tts-venv, VieNeu-TTS); never imports nve.

    <tts-venv python> -I tts_worker.py <request.json>

request: {"action": "enroll", "ref": wav, "out": voice.json}
         {"action": "say", "voice": voice.json, "text": str, "out": wav}
Prints one JSON line on stdout. VieNeu-TTS: https://github.com/pnnbao97/VieNeu-TTS (Apache-2.0, code and
v3 Turbo weights).
"""
import json
import sys


def main() -> None:
    req = json.loads(open(sys.argv[1], encoding="utf-8").read())
    import numpy as np
    from vieneu import Vieneu
    tts = Vieneu()
    if req["action"] == "enroll":
        emb, codes = tts.encode_reference(req["ref"], denoise=req.get("denoise", True))
        data = {"engine": "vieneu-v3-turbo", "speaker_emb": [round(float(x), 6) for x in np.asarray(emb).reshape(-1)],
                "codes": np.asarray(codes, dtype=int).tolist()}
        with open(req["out"], "w", encoding="utf-8") as f:
            json.dump(data, f)
        print(json.dumps({"ok": True, "out": req["out"]}))
    elif req["action"] == "say":
        d = json.loads(open(req["voice"], encoding="utf-8").read())
        voice = {"speaker_emb": np.asarray(d["speaker_emb"], dtype=np.float32),
                 "codes": np.asarray(d["codes"], dtype=np.int64)}
        audio = tts.infer(req["text"], voice=voice)
        tts.save(audio, req["out"])
        print(json.dumps({"ok": True, "out": req["out"]}))
    else:
        print(json.dumps({"ok": False, "error": f"unknown action {req['action']}"}))


if __name__ == "__main__":
    main()
