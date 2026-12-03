---
name: noir-motion-comic
description: Studio pipeline for faceless vertical (9:16) story series in a "noir motion comic" style, built entirely in code (Python + numpy + PIL + ffmpeg, no Blender, no AI video). Covers topic → numbered-scene script with hook / mid-hook / cliffhanger → approval gates → ElevenLabs voiceover with word timestamps → inked, halftoned, rain-and-blinds animation keyed to every word → burned-in word-highlight captions + SRT → -14 LUFS mix → QA and acceptance test → per-platform captions, hashtags and 3 thumbnails. Use it whenever the user gives a topic for the noir channel, asks for a noir / film-noir / detective / crime / mystery comic-style short, a "motion comic", Part 2 (or any later part) of a noir series, or asks about this style's look, characters, captions or renderer, even if they don't say "noir motion comic".
---

# Noir Motion Comic

A faceless channel of multi-part stories. Every frame should look like an inked and lit comic page that happens to
move. Everything is drawn by the engine in `engine/`, and the numbers in `references/style_bible.json` drive it.
Read the bible before changing any look parameter. To see what the style looks like, read
`references/reference_sheet.png` and `references/character_sheet.png`. `references/study_notes.md` explains
where each number comes from.

This channel has its own rules. They replace the faceless-shorts `CLAUDE.md` rules on three points: length is
30 s max per part (user rule 2026-12-03), the voice comes from the ElevenLabs API, and there is no host character (the host would sit outside the
safe zone). Everything else there still applies: facts sourced, private data never sent out, nothing posted
without the user's yes.

## Start here
- Read `PROMPT.md` (the master prompt: training, story craft, agents, gates, QA, delivery, self-improvement) and
  `memory/LEARNINGS.md` (rules from past feedback) **before every story**. Follow PROMPT.md line by line.
- Stories live in `Desktop/Noir Animation/<series>/part-N/` (`scripts/new_story.py "<Series>" <N> [--from prev]`;
  override with `NOIR_HOME`). Deliverables are collected by `scripts/deliver.py <dir>` (target ≤ 60 MB).
- Assets: `assets/registry.json` (every prop/rig/env/layout + quality score), `assets/audio/library.json`
  (licence + usage `bake`|`platform` for every track). Feedback goes to `memory/feedback_log.md`, then to a rule
  in LEARNINGS, then into code.

## Pipeline and gates (do not skip a gate except where the user waives it)
1. **Topic → script.** Write Part 1 as numbered scenes, plus a 3-5 line outline of later parts (see *Script rules*).
   Save it to `<project>/script.md`, and put `TTS_TEXT` in `story.py`.
2. **GATE 1:** stop and wait until the user approves or edits the script. Generate no audio before this.
3. **Audio:** `python scripts/tts.py <proj> --voice <voice_id>`. This writes `audio/voice.mp3` and
   `data/words.json` (word timings, caption text). The key is read only from `ELEVENLABS_API_KEY`. Never print,
   log, save or commit it. If the API is unreachable or the key is missing, say so and ask for the MP3 plus the
   ElevenLabs timestamps JSON (`tts.py <proj> --import a.mp3 t.json`). Never fake a voice.
4. **GATE 2:** the user listens and approves (or asks for another voice, speed or stability). Keep one voice per
   series and record it in `audio/voice.json`.
5. **Animate:** build the shots in `story.py` (see *Building shots*). Check `render.py <proj> --sheet` and
   `--stills t1,t2`, fix, then run `scripts/mix.py <proj>` and do the full `render.py <proj>`.
6. **QA:** run `scripts/qa.py <proj>`, then look at the pulled frames at 100% (*Acceptance test*). Fix and
   re-render until everything passes. Never show a failing video.
7. **Deliver** (see *Deliverables*). **GATE 3:** post nowhere until the user says yes explicitly.
8. **Next part:** copy the project, keep `ACCENT`, voice, characters and props, and add new scenes. The
   character silhouettes in `props.py` (`CLERK`, `GUEST`, or new ones added there) must not change between parts.

New project: `scripts/new_story.py` (copies `templates/story_template.py`). The worked demo is `examples/room-409/story.py`.

## Script rules
- Write for the ear: short sentences and plain words. Readable at about 2.4 words/s, so 30 s is at most 70 words; no spoken "Part two" outro, use the end card.
- **Hook (first 2-3 s):** a question, shock or threat, e.g. "The phone rang at 3:12 in the morning."
- **Mid-hook (about 45-55%):** a twist or escalation that resets attention.
- **End hook:** a cliffhanger or open question, and the narrator says plainly that Part 2 continues it.
- Each scene lists: narration, a one-line visual, the light direction, the mood, and any SFX text ("CRACK").
- Real events: invent no facts, cite sources in `script.md`, and mark anything uncertain with [?].
- `TTS_TEXT`: spell numbers the way they are spoken ("four-oh-nine") and map them for captions in `DISPLAY`
  ({'fourohnine': '409'}). Insert `[pause]` before reveals; it becomes a 0.6 s SSML break.

## Visual spec in one screen (numbers live in style_bible.json)
- **Palette:** ink #0A0A0C, paper #F1EDE4, pure black only in true shadow fills. Mid-greys come only from
  halftone. Use ONE accent per story (blood #B3121B / amber #D9A21B / teal #1E6F78) on ≤ 8% of a frame, and
  only on the thing the eye must land on.
- **Ink:** `Buf.stroke` draws variable-width, tapered, noise-edged lines that thicken on the shadow side
  (`bias`). Weights: hero 0.65% H, secondary 0.32%, hatch 0.12%. Shadows are solid black first, then
  `Buf.hatch` at 45°, with 135° cross-hatching only in the deepest areas. The line boil runs at 12 fps.
- **Halftone:** round dots on a 45° grid, bg pitch 12 px and fg 9 px (`fg=True` marks the subject). Light
  also prints as dots. Grain, fibre, dust, a short scratch, 20% vignette and a (2,1) px accent misregistration
  are all automatic in `compose`.
- **Light:** one hard key per shot, stated in the scene plan. Use blinds/grilles (`Buf.blinds`), long cast
  shadows, a rim on one edge (`Buf.rim`), and 40-60% black. Paint order matters: a solid fill blocks light and
  rain drawn *before* it, so draw glows behind the subject first.
- **Depth:** at least 4 layers through `Cam.P(pts, depth)`: far .2, mid .5, subject 1.0, fg 1.4. Every shot
  moves (`push()` 3-6% eased).
- **Ambient motion:** on every shot, from rain (`Buf.rain`, two speeds + splashes), motes (`Buf.motes`),
  flicker (sign, lamp, sconce), sway (keys, coat) or breathing. No still frame lasts more than 2 s.
- **Layouts** (`layouts.py`): full, stack2, stack3 (middle tallest), diagonal, inset, burst (art breaks the
  border). Never use the same layout twice in a row. Panels reveal on their word (pass `reveal` from word times).
- **Safe zone:** key art and text stay inside x 60-1020, y 250-1470. Keep focal points above y about 1100,
  because captions live at y 1150-1400.
- **Transitions:** `cut` on the beat, `whip` (motion-blurred) for momentum, `tear`/`shatter` for shocks, `ink`
  bleed for calm or dread. No fades.
- **Impacts:** `Shot.impacts=[(t, dict(punch=.04-.08, shake=6-10, flash='white'|'black'|None))]` gives a
  2-3 frame flash, a zoom punch, and a decaying shake blurred over 4 sub-frames.
- **SFX lettering:** `Shot.sfx=[(t, 'CRACK!', x, y, angle 3-12°, 'paper'|'accent', size)]`, Bangers with a
  heavy outline and an 8% pop. `mix.py` puts a sound on every SFX, transition and impact automatically.
- **Captions:** Anton 70 px, 6 px outline, hard shadow, active word in the accent, emphasised words (`EMPH`)
  +10%. 3-6 words and at most 2 lines, centred near y 1300. Override per shot with `Shot.caption_y`. The SRT is
  written next to the MP4.
- **Format:** 1080x1920, drawn at 2x (`NOIR_SCALE=1.5` if slow), 30 fps, x264 CRF 18 slow + maxrate 7M (≈50 MB per minute) yuv420p High
  BT.709, +faststart, AAC 256k, -14 LUFS / -1 dBTP. Rendering is one clip per shot (tmp file renamed on exit
  0), then the concat demuxer with `-c copy`, then the audio added with `-c:v copy`.

## Building shots (`story.py`)
```python
def s_corridor(tl):
    t0, t1 = tl.at('nobody had slept'), tl.at("i'm walter")     # keyed to word timestamps
    def full(b, t):                                             # t is GLOBAL time
        cam = push(t - t0, t1 - t0, 1.0, 1.16, cy=760)          # slow, motivated push
        P.corridor(b, cam, t, (540, 760))                       # 4 depth layers inside the prop
        b.motes(cam.P([(400,600),(680,600),(800,1400),(300,1400)], .5), 26, 3, t)
    return Shot('corridor', t0, t1, lambda page, t, d: LY.full(page, full, t), 'ink', trans_dur=.4)
```
- `tl.at(phrase, occ)` / `tl.end(phrase)` find words (case and punctuation ignored, `occ` = nth occurrence).
- Props and rigs are in `engine/props.py`: characters (`clerk_bust`, `guest`, `hand`), props (`desk_phone`,
  `receiver_shape`, `wall_clock`, `key`, `key_wall`, `desk_lamp`, `ledger`, `switchboard`, `elevator_dial`,
  `doors`, `neon_sign`, `street_lamp`, `window_blinds`) and environments (`corridor`, `facade`, `stairs`).
  Add new props there (central, reusable), never only inside a project. Add at least 2 new props per story.
- Aim for an average shot of 1.5-3.5 s. Long narration beats are split with in-shot panel reveals.
- Per-shot checklist: focal point + light source? ≥ 4 depth layers and how they move? ambient motion? layout
  different from the previous shot? accent only on the key thing? does it work as a screenshot? weights,
  halftone and grain from the bible (no hand-tuned grey fills)?

## Commands
```bash
E=~/.claude/skills/noir-motion-comic
python $E/engine/render.py <proj> --sheet            # contact sheet (estimated timing until words.json exists)
python $E/engine/render.py <proj> --stills 1.2,30.5  # full-size frames in <proj>/review/
python $E/scripts/tts.py <proj> --voice <id>         # gate-1 approved text -> voice + words.json
python $E/scripts/mix.py <proj>                      # voice + rain + drone + music (ducked) + cue sounds, -14 LUFS
NOIR_PROCS=10 python $E/engine/render.py <proj>      # full render -> renders/final.mp4 + final.srt
python $E/scripts/qa.py <proj>                       # technical QA + pulls 6 random and the busiest frames
python $E/scripts/thumbs.py <proj> "t1,t2,t3" "HEADLINE ONE?|TWO|THREE"   # 3 thumbnail options
python $E/scripts/style_sheet.py                     # regenerate reference + character sheets
python $E/scripts/audio_fetch.py                     # (re)download the licensed music library (CC BY, git-ignored)
python $E/scripts/synth_sfx.py                       # (re)build our own thriller SFX kit (risers, hits, heartbeat...)
python $E/scripts/audio_catalog.py                   # assets/audio/index.html audition page + sampler.mp3
```

### Sound design (every part)
- Music bed: pick from `assets/audio/library.json` `music` (noir-jazz / suspense / dark-score) by the story's mood.
  In `story.py`: `MUSIC = '<id>'`, `MUSIC_GAIN_DB` (offset in dB from the auto-levelled bed, default 0; -3 quieter, +3 louder), `MUSIC_START_S` (skip intros). It is ducked under
  the voice automatically. Every baked CC BY track's `credit_line` goes into `post.md` (both platforms).
- Tension stings from the synth kit: `STINGERS = [('<word phrase>' | seconds, '<kit id>', gain_dB, offset_s)]`.
  Pattern: `reverse-swell` ~1.5 s before the twist word, `hit-boom` or `braam` ON it, `heartbeat-60` under a
  confession, `riser-4s` ending on a cut, `cylinder-click` per chamber, `sub-drop` into black.
- Trending songs: library `trending` (usage `platform`). Never baked; named in `post.md` for in-app adding.
Without `data/words.json`, timing is estimated (2.45 w/s). That is fine for previews but never for delivery;
`qa.py` fails it.

## Acceptance test (before showing anything)
View 6 random frames at 100% (from `qa.py`). Reject and redo the video if any frame shows: a flat vector look
with uniform strokes, smooth digital gradients (outside smoke and light), stair-stepping, mushy or blurry
halftone, text outside the safe zone, inconsistent characters, an empty or lifeless shot, or a generic stock
transition. Also check: A/V sync at the start, middle and end; caption spelling against `TTS_TEXT`/`DISPLAY`;
no flicker or tearing; the hook lands in the first 3 s. Fix the cause in the engine, prop or shot, re-render,
re-check.

## Deliverables (per part, in `Desktop/Noir Animation/<series>/part-N/deliverables/`)
- `final.mp4`, `final.srt`, `script.md` (the approved script), `thumb_1..3.jpg` (1080x1920; the headline ends
  in "?", ≤ 6 words, peak moment or reaction, never a calm wide shot), `post.md` with platform-specific copy:
  - **YouTube Shorts:** title ≤ 60 chars (curiosity gap) + 2-line description + 3-5 hashtags incl. #Shorts
  - **Instagram Reels:** hook line, 2-3 line caption, "Part 2 tomorrow", 4-6 hashtags
  - **TikTok:** one punchy line + question to drive comments, 3-5 hashtags
  - **X:** one sentence + the open question, ≤ 2 hashtags
  - A short note on what Part 2 covers.
- Then **stop for Gate 3.** Posting needs the user's explicit yes, one platform at a time.
