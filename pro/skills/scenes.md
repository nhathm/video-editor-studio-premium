# Moving scenes and person motion (keyed person: green screen or background removal)

Only where `nve effects` lists `bob` (Pro and Premium). Two parts, both on the keyed person's project
(`style.key.enabled`; background and person size as in `references/greenscreen.md`):

## Video background ("nền video", "đặt vào cảnh …", "bay giữa đồng hoa")

```jsonc
"background": {"type": "video", "asset": "assets/meadow.mp4", "in": 2.0}          // one scene, looped if short
"background": {"type": "sections", "dots": false, "sections": [                    // one scene per part, cross-faded
  {"start": 0, "video": "assets/bg/poppy.mp4", "in": 2.0}, {"start": 5.2, "video": "assets/bg/snow.mp4"}]}
```

Scenes are cropped to fill, without sound. When the user asks you to find footage: free licences only (Pexels,
Mixkit), vertical 1080×1920 when there is one, people-free; show a contact sheet of the picks; copy them to
`assets/bg/` and write the source ids and licence in `brief`.

## Person motion: layer effects in `style.person.effects`

They move or mask the keyed person over its background (never on a range; `from` / `to` = output seconds):
`bob` (up and down: `amp` of the height, `period` s), `sway` (`deg`, `period`), `drift` (slow move by `dx` / `dy`
of the frame over its window), `pulse` (size, `amount`, `period`), `edge-fade` (`side`, `size`: the side the camera
cut dissolves). Preset **float** ("bay", dreamy scenes): `nve effects preset float` prints
`{"scale": 0.75, "y": 0.14, "effects": [bob, sway, edge-fade bottom]}` for `style.person`; change or drop any part.
