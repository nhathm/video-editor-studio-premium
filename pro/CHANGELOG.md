# Pro changelog

Pro-only changes (this folder is not exported). Same version numbers as the main CHANGELOG.

## Unreleased
- Better green screen on the Mac: a new keyer (`ibk`) gives finer hair without a green fringe and runs about
  twice as fast as before (0.25 s per 1080p frame). Windows and claude.ai keep the current keyer.
- Background removal without a green screen on the Mac: `"style.key": {"enabled": true, "mode": "matte"}` puts
  the person from an ordinary room or street clip on a new background (MatAnyone 2, installed on first use,
  about 0.6 s per frame; Apple Vision and HyperFrames as fallbacks). Pro only: MatAnyone 2 is non-commercial.
- Moving scenes behind a keyed person (Pro and Premium): a video background, one scene per part with
  cross-fades, and person motion as layer effects (bob, sway, drift, pulse, edge fade) with a "float" preset
  for a flying look. Guide: pro/skills/scenes.md.

## 1.0.13 — 2026-12-05
- No Pro-only changes (transcript changes are in the main CHANGELOG).

## 1.0.12 — 2026-12-05
- No Pro-only changes (skill routing and workspace CLAUDE.md are in the main CHANGELOG).

## 1.0.11 — 2026-12-04
- No Pro-only changes (render tags and colour fixes are in the main CHANGELOG).

## 1.0.10 — 2026-12-03
- No Pro-only changes (Windows install guide is in the main CHANGELOG).

## 1.0.9 — 2026-12-03
- `nve voice say --bright`: a livelier take of a cloned voice (pitch +1.5 semitones keeping the formants, tempo
  x1.06, presence EQ, light compression), applied before the voice-over is timed so captions match.
- A voice-over script can say a word one way and caption it another: `{pích cơ bôn|pickleball}`,
  `{câu lạc bộ|CLB}`.

## 1.0.8 — 2026-12-01
- No Pro-only changes (asset libraries and the removal of the Pixabay SFX are in the main CHANGELOG).

## 1.0.7 — 2026-11-29
- No Pro-only changes (macOS ffmpeg-full fix is in the main CHANGELOG).

## 1.0.6 — 2026-11-29
- Removed from git (ADR 047): `pro/packs/sfx-extra` (7 sounds, licence unknown) and `pro/packs/bgm/acoustic-01`
  (HeyGen terms). The owner keeps them in the workspace (`custom/sfx/`, `library/bgm/acoustic-01/`). CC0 / CC BY
  replacements still to come.
- yt-dlp is pinned with hashes (`pro/python/requirements-ref.txt`, ADR 049); `nve update-ytdlp` upgrades it on
  request, and `reference-style.md` runs it once when a public link fails.
- Pro features are gated by `nve.edition.has()` (`pro_assets`, `pro_items`, `pro_commands`; ADR 046).
- `pro/tests/conftest.py` turns on the engine contract checks (ADR 048).

## 1.0.5 — 2026-11-29
- Git resources (whisper model mirror) in core for every edition (ADR 044).
- Editions: Pro, Standard, Free (ADR 043). `build/export_public.py <standard|free>` replaces `build/export_free.py`;
  `editions/{cloud,local}-standard.json` back for the cloud zip. Standard and Free carry the same files for now.
- `nve drive list/pull` walk subfolders of google-raw-input (depth 3): names are paths (`Video-1111/a.mov`),
  `pull --folder`, `folder_not_found` with `folders`; local copies keep the subfolder. Tested on real Drive.

## 1.0.4 — 2026-11-17
- **Cloned voices** (Claude Code on the computer only; `pro/skills/voice.md`, `pro/python/nve_pro/voice.py`):
  `nve voice clone <audio|video>` learns a voice from 3–15 s of speech (VieNeu-TTS v3 Turbo, Apache-2.0, CPU/ONNX)
  and plays a sample; `nve voice save "<name>"` keeps it in `<workspace>/custom/voices/`; `nve voice list`;
  `nve voice say --project <p> --voice <name> --text …` writes `voice/<id>.wav` (at -14 LUFS) and a caption
  transcript whose text is the script (timed by the transcribe chain, aligned with difflib), plus the
  `tracks.audio` entry. Uses: a voice-over from a script, or redoing a sentence over a muted range. The engine
  lives in its own venv (`~/.nve/tts-venv`, installed on first use, ~800 MB) and runs `tts_worker.py`.
  Tried for real on an M1: install + clone 58 s, 10 s of speech in ~14 s; photo slideshow rendered with the
  owner's voice.

## 1.0.3 — 2026-11-16
- `GOOGLE-DRIVE.md` ships in Free; the Free README links it. Drive tested end to end on a real iPhone video.

## 1.0.2 — 2026-11-16
- Google Drive moves from Pro to every edition (ADR 041): `core/nve/drive.py`, guide `skills/nve/references/drive.md`
  (a SKILL.md row points to it), tests `core/tests/test_drive.py`.
- Drive fixes from the first real run: rclone download sends its own User-Agent (downloads.rclone.org answered 403
  to urllib's); `status` keeps rclone's low-level retries (Drive rate limits showed as `drive_unreachable`);
  `pull --file` with an unknown name → `file_not_found` + the list; `pull --link` always names the file.

## 1.0.1 — 2026-11-16
- Google Drive in / out for Claude Code on the computer (`nve drive setup|status|list|pull|push`, `pro/skills/drive.md`, `/nve setup-gg-drive`): for a user on Remote Control whose phone videos are over the attachment limit. Drive `nve/google-raw-input` → `<workspace>/google-drive/google-raw-input`, finished renders → `<workspace>/google-drive/google-edited-output` → Drive `nve/google-edited-output`. Uses rclone v1.76.0, installed into `~/.nve/bin` and checked against its SHA-256; sign-in only at the computer (5-minute limit); every other command fails fast. Several files → numbered choice; Drive links; never deletes; no share links. Not registered on claude.ai. Tests with a fake rclone (real sign-in not tried yet).
- Editions: Pro and Free only (ADR 039). Standard and Newbie are no longer exported; `build/export_free.py` is the single public export and the edition tier is `free` (was `standard`).
- Reference style is Pro only again (no longer exported). The whisper model mirror (`editions/newbie/overlay/`) is removed; whisper models come from Hugging Face only.

## 1.0.0 — 2026-11-16 · first official release
- Reference style (`nve ref`, `nve style`, `pro/skills/reference-style.md`) is also exported to the Newbie edition (`pro/python/nve_pro`, the guide and `pro/tests` only; packs and this changelog stay private). Its texts no longer say "Pro".
- The whisper model mirror (`nve.resources`, `resources.json`) is no longer in Pro: it lives in `editions/newbie/overlay/` and only the Newbie export carries it.

## 0.9.0 — 2026-11-14
- Reference style (`pro/skills/reference-style.md`): `nve ref <project> <link|file>` downloads a public sample (yt-dlp without cookies) or takes a file, measures shots, pace and the soundtrack, and lays out sheets (overview, one frame per shot, 8 fps entrance strips). Claude writes the sample's design language to `analysis/style_dna.json` (`nve.style_dna/2`: reusable style tokens, signature moves with when they fit, what to apply, what nve cannot do yet); `--check` validates it, `--clean` deletes the sample and sheets.
- Saved styles: `nve style save <project> [name]` keeps a style DNA in `<workspace>/custom/styles/`; `nve style list | show`; `nve style apply <project> <name>` sets fonts, palette, caption, look, background, speed and music on any storyboard, re-applies the user's taste so it still wins, and returns the signature moves, stamp defaults and density limits for planning.
- Code in `pro/python/nve_pro` (download, sheets, ref, styles, schema), loaded through `nve.pro`; the commands are only registered when `pro/` is present, so other editions stay silent about them. nve-setup installs / upgrades yt-dlp only here; `nve doctor` shows it. Tests in `pro/tests`.
