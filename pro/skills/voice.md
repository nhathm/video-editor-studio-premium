# Cloned voices (Claude Code on the user's computer only)

The user can have nve speak in **their own voice** (or the voice of someone who agreed to it): learn the voice
from a short recording once, save it under a name, then turn any text into speech with it. Two uses:
- **Voice-over from a script**: a product video or a photo slideshow with no speech; the user gives (or you
  write with them) the script, nve reads it in their voice, captions follow the voice.
- **Redo a sentence**: in a talking video, a sentence came out wrong (slip, wrong word, bad sound); nve says
  the right sentence in their voice and plays it over that moment.

Not on claude.ai (`nve voice` does not exist there): never mention it there.

## Clone a voice (the user asks for it, e.g. "clone giọng tôi", "dùng giọng tôi đọc")

1. Consent: clone only the user's own voice or one they have the right to use. If they ask for a famous or
   unknown person's voice, say in one line that nve only clones voices with that person's permission, and stop.
2. `nve voice list`: if a saved voice fits ("giọng tôi" and there is one saved for them), offer to use it
   instead of cloning again.
3. Ask for **one audio or video file** of that voice: 5–15 seconds of clear speech, one person, little noise or
   music (a phone voice memo is fine). A video works too; nve takes its sound.
4. `nve voice clone <file>` (when the speech starts later in the file: `--start <seconds>`). The first time it
   installs the voice engine (a few minutes, once) — tell the user to wait. It returns `sample`: let the user
   listen to it (send the file).
5. Ask what name to save the voice under (e.g. "Giọng Rio"), then `nve voice save "<name>"`.
   `reason: "exists"` → ask whether to replace that voice (`--replace`) or pick another name. If the sample does
   not sound like them, ask for a cleaner or longer recording and clone again (the unsaved clone is replaced).

Saved voices stay on this computer, in the workspace; the next videos reuse them by name (`nve voice list`).

## Voice-over from a script

1. Agree on the script with the user (short sentences, numbers and brand names written the way they are said).
   A word said one way and shown another goes in braces: `{pích cơ bôn|pickleball}`, `{câu lạc bộ|CLB}` (spoken
   before `|`, captioned after; `{ờ|}` is said but not captioned). Never merge transcript words by hand.
2. `nve voice say --project <p> --voice "<name>" --text "<script>"` (long scripts: `--text-file`). It writes
   the speech, its captions timing and returns `track`, `duration`. The user wants it livelier / more upbeat →
   add `--bright` (pitch +1.5 semitones keeping the voice's character, a bit faster, clearer); the engine has no
   emotion control, so this is the only knob besides re-cloning from a livelier recording. Several parts (one per scene) → one `say`
   each (`vo1`, `vo2`, …).
3. Add `track` to `tracks.audio` with `at` = the output second where it starts. Make the video ranges cover
   the speech (picture length ≥ voice end); with photos, hold each photo for its sentence. Set the clips' own
   sound to mute (`sources[].audio = "mute"` or `"mute": true` on the ranges) unless the user wants it.
4. bgm at about 0.08–0.1 under the voice. `nve plan refresh` → captions now come from the voice-over.

## Redo a sentence in a talking video

1. Find the bad sentence in the transcript (output times from `storyboard.md`), agree on the right text.
2. `nve voice say --project <p> --voice "<name>" --text "<right sentence>"` → `duration` = D.
3. In `tracks.video`, make the range(s) of that sentence last about D and set `"mute": true` on them (their
   words disappear from the captions). Add `track` with `at` = that range's output start.
4. Lips will not match: cover the moment with B-roll (`core:media.frame`, `core:media.wall`) or a product /
   photo range. Tell the user in one line that this part is a recreated voice.

## Rules

- Never pass a cloned voice off as a real recording in a way that could mislead (fake statements, other
  people). For the user's own content it is fine.
- If `timed_by_ear` is false (no transcription engine), captions are spread evenly over the speech: check them
  on the preview.
- Engine errors: retry is automatic; on a second failure say it in one line and keep going without the voice.
