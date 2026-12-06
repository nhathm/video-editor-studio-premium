# Background removal and the better green screen (Pro edition, Mac)

Two things, both in the `key` socket, both only where `nve engines` shows `ibk` / `matanyone2` as available
(Pro edition on a Mac; never in Premium or Standard, never on claude.ai or Windows: there the green screen
uses `keyfill` as before and background removal does not exist, so do not offer it).

- **Green screen** looks better by itself: `ibk` heads the chain (IBK colour keyer, finer hair, no green
  fringe, ~0.25 s per 1080p frame, no download). Nothing to set.
- **Background removal without a green screen**: the user filmed in a room or on the street and wants the
  person on a new background ("xoá phông", "tách người ra khỏi nền", "thay nền"). Set it yourself in S3:

```jsonc
"style": {
  "key": {"enabled": true, "mode": "matte"},
  "background": {"type": "gradient", "colors": ["#E7EEFF", "#9FB6FF"], "angle": 160, "glow": true, "dots": true},
  "person": {"scale": 0.9, "y": 0.0}
}
```

Background and person size work as in `references/greenscreen.md`. The person must be in the first frame
(the matte starts from it): if the clip opens on something else, cut so it starts on the person.

## Engines for `mode: matte` (chain `matanyone2` → `vision` → `hfmatte`)

| engine | speed (M1, 1080p) | notes |
|---|---|---|
| `matanyone2` | ~0.6 s per frame (30 s clip ≈ 9 min) | best: steady edges, keeps what the person holds (laptop, cup). First use installs it (~1 GB, a few minutes): tell the user before the first preview. |
| `vision` | ~0.16 s per frame | Apple Vision only; objects in the hand may be cut away (render `notes` say so: pass it on in one line) |
| `hfmatte` | ~0.34 s per frame | HyperFrames matte; can keep bits of the background (leaves, furniture) |

Tell the user the preview of a background-removal project takes longer (the matte runs on the cut).
Things left at the edge of the frame or touching the person (a chair back, a shelf right behind the head)
may stay; say so if the user asks why.
