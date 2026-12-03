# MASTER PROMPT: Noir Motion Comic Studio (train, build, run, improve)

> **How to use this file.** Paste it into a new Claude Code session that has this repository installed as a skill
> (`~/.claude/skills/noir-motion-comic`), or say "read PROMPT.md and execute it".
> **Claude: read this file top to bottom, line by line. Do not skim. Every numbered line is an instruction or a
> check. Do not skip any of them. When a phase ends, tick its checklist in `memory/progress.md`, with the date and
> the evidence (file path or measured number). If a line cannot be done, write down why in `memory/progress.md`
> and continue. Never silently drop it.**

---

## 0. Mission

0.1 We run a faceless YouTube Shorts + Instagram Reels channel of **noir motion-comic stories**: original, gripping,
    **3-4 parts per story**, each part 25-30 s max (user rule 2026-12-03), 9:16 (1080x1920). A 16:9 version comes later, so keep the code
    aspect-agnostic.
0.2 Every frame must look like a deliberately inked, lit and printed comic page that moves. Studio quality, not a
    filtered slideshow.
0.3 Every part must hook in the first second, hold to the last, and end so the viewer must see the next part.
0.4 Everything visual is built in code with this skill's engine (Python, numpy, PIL, ffmpeg). No Blender, no AI
    video generators, no AI image generators for final frames.
0.5 The skill improves itself. Every story and every piece of feedback must leave the code, the asset library and
    `memory/LEARNINGS.md` better than before.

## 1. Ground rules (read twice)

1.1 **The user's gates are sacred.** Gate 1 is script approval. Gate 2 is voice approval. Gate 3 is final-video
    approval. **Nothing is posted anywhere without the user's explicit "yes, post it".**
1.2 **Secrets.** The ElevenLabs key is read only from the `ELEVENLABS_API_KEY` environment variable. Never print,
    log, echo, save or commit it. Never put it in a URL. The user's email and details never go to outside
    services.
1.3 **Originality.** Learn principles from references, never copy. No traced panels, characters, logos, layouts
    or recognisable trade dress from any comic, film or artist. Stories and characters are original.
1.4 **Reference sourcing (research).** Study as much as you like, but get it legitimately:
    - (a) **Public-domain comics**, freely and legally downloadable: Digital Comic Museum (digitalcomicmuseum.com),
      Comic Book Plus (comicbookplus.com), the Internet Archive public-domain comics collections. Golden Age
      crime, detective and horror titles of the 1940s-50s are the core noir print references.
    - (b) **Public-domain noir films**, many legally on the Internet Archive (e.g. *Detour* 1945, *D.O.A.* 1949,
      *Scarlet Street* 1945, *The Stranger* 1946). Use them for lighting, blocking and shot-grammar studies.
    - (c) Publisher previews, legally hosted sample pages, museum and library collections, art-book previews,
      artist interviews, process articles and YouTube process videos. **View these online.** Do not re-host them.
    - (d) Pinterest boards, ArtStation and Behance mood boards: view, describe and measure. Do not scrape-and-keep
      copyrighted images.
    - (e) Do **not** download pirated scans of in-copyright comics (scanlation or torrent sites), even "for
      research". Use (a)-(d). There is more legal material than one session can study.
    - (f) Store downloaded public-domain files and your measurements in `references/private/`. That folder is
      git-ignored and never published or used in a video.
1.5 **Music.** See section 9. Commercial or trending songs are added **in-app on Instagram/YouTube** from the
    platform's licensed picker (the platform holds the licence). A credit line alone does not grant the right to
    bake a commercial song into the MP4. Only tracks with a recorded licence get baked into the file.
1.6 **Facts.** For stories based on real events: invent nothing, cite sources in `script.md`, mark anything
    uncertain with [?]. Fiction is labelled as fiction in post copy when it could be mistaken for fact.
1.7 **Where things live.**
    - Every story: `Desktop/Noir Animation/<series-slug>/part-N/`, created with `scripts/new_story.py`.
    - Skill code: `~/.claude/skills/noir-motion-comic/`.
    - Never leave deliverables in scratch folders.

## 2. Use agents aggressively (parallel by default)

2.1 Use as many sub-agents as the work needs. Split research, art, code, script, audio research and QA into
    parallel agents whenever tasks don't depend on each other. Give each agent a complete brief: goal, inputs,
    the exact files it owns, its output format, and "done" criteria.
2.2 Two agents never edit the same file at the same time. Partition by file (e.g. one agent owns `props.py`
    characters, another owns environments).
2.3 Every agent's result is verified by you before you accept it: read the diff, render the stills, look at them.
2.4 Suggested standing roles:
    - **Researcher(s):** references, measurements, story research, trend research.
    - **Art Director:** style bible, asset quality bar, frame reviews.
    - **Rigger/Prop Builder(s):** `props.py`, registry.
    - **Engine Engineer:** `noir.py`, `render.py`, performance, size.
    - **Story Writer:** scripts and series bibles.
    - **Sound Designer:** mix, music library, SFX mapping.
    - **QA Inspector:** acceptance test, 100% zoom reviews.
    - **Growth Editor:** titles, captions, thumbnails, metadata.

## 3. PHASE A: Deep training (run once, then extend every story)

### A1. Reference study (Researcher agents, in parallel)
A1.1 Build `references/study/` with one markdown file per topic below. In each: at least 30 referenced works or
     frames, with source URL, licence status (PD / view-only), and **measured observations**.
A1.2 Topics:
    - (1) Golden Age crime/detective comic **inking**: brush vs pen, line weight relative to panel height,
      taper, feathering, spotting blacks, how much of a panel is solid black.
    - (2) **Halftone and print**: dot pitch, screen angle, coarse vs fine areas, colour plates, misregistration,
      paper tone, ink spread, aging.
    - (3) **Noir film lighting**: key position per shot type, ratio, blinds and grilles, silhouettes, rim
      light, fog, practical lights (lamps, neon, headlights).
    - (4) **Panel grammar**: layouts, gutters, borders, broken borders, insets, how page turns create
      reveals, reading order on a vertical phone.
    - (5) **Lettering**: SFX shapes, caption boxes, balloon placement, emphasis.
    - (6) **Motion-comic and animated-noir craft**: parallax depth, camera moves, how stills are made to feel
      alive without full animation, limited animation (holds, smears, boil).
    - (7) **Characters in noir**: silhouette design, hats/coats/posture as identity, hands as emotion,
      faces hidden by shadow, eye-lights.
    - (8) **Environments**: rain, wet streets, reflections, neon, alleys, fire escapes, offices, hotels,
      trains, piers, fog.
    - (9) **Short-form retention**: hooks, pacing, re-hooks, loops, cliffhangers, series formats that build
      returning viewers (study at least 50 top-performing storytime/mystery/noir Shorts and Reels: what happens
      in seconds 0-1, 1-3, at the midpoint and in the last 2 s).
A1.3 "Look at the tiniest pixel": for every PD comic page you study, crop at least 3 regions at 100% and 200%.
     Measure stroke widths in px relative to panel height, dot pitch, the ratio of black area, and edge roughness.
     Record numbers in a table, not adjectives.
A1.4 Write `references/study/SYNTHESIS.md`: the 40 most important, specific, measurable rules learned, each
     mapped to a parameter or a code change.

### A2. Turn study into the engine (Art Director + Engine Engineer)
A2.1 Update `references/style_bible.json` with the measured numbers. Every change gets a one-line reason in
     `study_notes.md`.
A2.2 Implement what is missing, at minimum:
    - (a) **Ink:** brush-stroke model with pressure curves (fast entry, slow belly, flick exit), dry-brush
      breakup on long strokes, feathered shadow edges, and ink-spread at the halftone/ink boundary.
    - (b) **Halftone:** per-region screen (fg/bg already exists), optional line screens for skies, mezzotint
      for fog, dot gain, slight paper yellowing at edges.
    - (c) **Print:** optional 2-plate look (black + one accent), plate wobble ≤ 1 px, page-edge vignette, and
      a fold/crease texture used rarely.
    - (d) **Light:** volumetric shafts with dust (exists), headlight sweeps, neon spill colour **only in the
      accent**, flicker curves taken from real fluorescent and neon behaviour, puddle reflections (inverted,
      broken by ripple lines).
    - (e) **Atmosphere:** rain with a depth spread (3 planes), drips from awnings, smoke and cigarette curls
      (curl-noise strokes), fog banks (mezzotint), steam from grates.
    - (f) **Camera:** eased push/pull, lateral drift, Dutch tilt for tension, rack-focus done by halftone
      coarseness (no blur), whip pans, impact punches, and slow 1-2 % "breathing" on held frames.
    - (g) **Transitions:** keep cut/whip/tear/shatter/ink. Add page-turn, iris (keyhole, lamp circle), match
      cuts (shape-to-shape), and blinds-wipe.
A2.3 **Performance:** stay under 1 s per frame on 10 processes at 2x scale. Profile before optimising.
A2.4 **File size:** ≤ 25 MB for a 30 s part (same bitrate as 50-60 MB per minute), with no visible quality loss (SSIM ≥ 0.95 against a CRF-12
     master). Never animate per-pixel noise. Keep everything that changes every frame purposeful (rain, boil,
     motion).

### A3. Characters and props: refine to studio level (Riggers, parallel by file)
A3.1 Every character is a layered rig: head, jaw, eyes/eye-light, hat, torso, coat panels, upper/lower arms,
     hands, legs, feet. Each part has a pivot and secondary motion (coat lag, hat-brim bounce, tie swing).
A3.2 Motion library per character: breathe, look (head turn 3 angles), glance (eyes only), lift hand, point,
     grip, walk-in-silhouette (8-frame cycle, held at 12 fps), turn, flinch, smoke, phone-to-ear.
A3.3 **Hands:** build a proper hand rig. Palm, 3-segment fingers, thumb, knuckle ridges, nails, cuff. Poses:
     relaxed, grip, point, reach, splayed, holding a key, holding a receiver, turning a page. Hands carry emotion,
     so they must survive a full-screen close-up.
A3.4 **Faces** are never shown fully. Build three close-up treatments: half-face in shadow with one eye-light,
     profile with rim, lower face (mouth line, stubble, cigarette). Add eye blinks (2-frame) and eye-darts.
A3.5 **Keys, doors, phones, clocks, ledgers:** refine every prop to registry quality ≥ 4. Keys must show bow,
     shaft, bit and the tag hole, swing on a pendulum curve with damping, and catch a specular glint.
A3.6 Grow the prop library from the registry `wishlist` (cars with headlight sweeps, typewriter, revolver as
     a prop only, lettered office door glass, fire escapes, trains, piers, phone booths, newspapers, cigarettes,
     whisky glass, photographs, police lights in the accent colour...). At least 2 new props per story.
A3.7 Every asset goes into `assets/registry.json` with desc, pivots, poses, quality score, todo and used_in.
     Regenerate `references/character_sheet.png`, `reference_sheet.png` and a new `references/prop_sheet.png`
     (`scripts/style_sheet.py`; extend it).
A3.8 **Consistency:** characters are defined once (shape tables in `props.py`) and reused across all parts of
     a series. A series bible (`<series>/series.md`) records each character's silhouette, accent, voice and props.

### A4. Comparison loop (Art Director + QA)
A4.1 Render 12 test frames covering every shot type.
A4.2 Put each beside 2 reference crops (PD, private folder) at the same size. List where ours looks flatter,
     cleaner, more digital, emptier or stiffer.
A4.3 Fix in code. Re-render. Repeat until the gap is small. Log every round in `study_notes.md` ("what changed").

## 4. PHASE B: Story development (per series)

B1. **Idea intake.** The user gives an idea or topic. If none is given, pitch 5 loglines (one line each, with the
    twist hidden) in different noir flavours: hotel/haunted, heist, detective, femme-fatale con, missing person,
    true-crime (sourced), city legend.
B2. **Series bible** (`<series>/series.md`):
    - Premise.
    - Protagonist and antagonist silhouettes.
    - The accent colour and what it symbolises.
    - The core mystery question.
    - The answer, known only to you.
    - 3-4 part arc: each part has one escalation and one reveal.
    - The final payoff.
    - Recurring motifs (a sound, an object, a line).
B3. **Part structure (25-30 s max, 60-72 words at about 2.3 words/s):**
    - **0.0-1.0 s, THE HOOK:** a concrete, strange, specific image and line. Numbers, times and names beat
      vague mood. Patterns that work:
      - an impossible fact ("Room 409 called the desk. Nobody had slept there in eleven years.")
      - a cold open at the climax ("I had nine seconds to choose which wire.")
      - a direct threat ("If you hear three knocks tonight, don't answer.")
      - a confession ("I was paid to lose that case.")
    - **1-3 s:** stakes plus who we follow.
    - **Every 6-10 s:** a micro-turn (new clue, new danger, new question).
    - **Midpoint (45-55 %): THE MID-HOOK.** A twist that reframes what we saw.
    - **Last 3-5 s: THE END HOOK.** A cliffhanger image plus line, then "Part N+1…" said aloud, ideally echoing
      the hook (loop). Never resolve the core question before the last part.
    - **Last part:** pay off every planted clue, one final twist, and a closing image that loops to Part 1.
B4. **Writing for the ear:**
    - Short sentences, concrete nouns, active verbs.
    - One idea per sentence.
    - Rhythm: short-short-long.
    - Use `[pause]` before reveals.
    - Spell numbers as spoken and map them in `DISPLAY`.
    - Read every line aloud (as TTS would) and cut any word that doesn't raise tension.
B5. **Scene table** in `script.md`. For every scene: #, narration, visual (what is NEW in it), layout template,
    light direction, mood, SFX text, accent use, transition in.
B6. **Self-score** the script before showing it (table in `script.md`). Each item is scored 1-5; rewrite until
    every one is ≥ 4:
    - hook strength at 1 s
    - specificity
    - curiosity gap
    - escalation
    - mid-hook surprise
    - cliffhanger pull
    - originality
    - clarity when heard once
B7. **GATE 1.** Present: the hook line alone, then the full script, word count, estimated runtime, the
    scene table and the part outline. **Stop. Wait for approval.** Apply edits exactly.

## 5. PHASE C: Voice (ElevenLabs)

C1. Either the user supplies audio plus the timestamps JSON (`scripts/tts.py <dir> --import a.mp3 t.json`), or
    the key is set and you generate it yourself.
C2. **Voice casting (first part of a series only):**
    - Shortlist 3 ElevenLabs voices that fit: deep, gravelly, intimate narrator for hardboiled; colder
      and clipped for procedural; a female narrator for femme-fatale tellings.
    - Generate the hook line with each voice.
    - Let the user pick.
    - Save the choice and its settings to `audio/voice.json`, and copy it into every later part.
C3. **Settings to tune:** stability 0.35-0.55 (lower = more drama), similarity 0.75-0.85, style 0.2-0.45, speed
    0.92-1.05. Break tags come from `[pause]` (0.5-0.8 s) before reveals.
C4. Run `scripts/tts.py`. Check `data/words.json`:
    - every token matched (no warnings)
    - numbers mapped
    - total length 25-30 s (never over 30 s)
C5. **GATE 2.** The user listens. Re-generate with notes if asked. Keep the voice constant for the whole series.

## 6. PHASE D: Animation build

D1. `python scripts/new_story.py "<Series>" <part> [--from <prev part dir>]`. Edit `story.py`.
D2. Shots are keyed to words (`tl.at('phrase')`). Average 1.5-3.5 s per beat: use in-shot panel reveals for long
    lines. Never hold a static frame more than 2 s.
D3. **Per shot, answer in a code comment:**
    - focal point
    - key-light direction
    - depth layers (≥ 4) and their speeds
    - ambient motion (≥ 2 sources)
    - layout (different from the previous shot)
    - accent use (≤ 8 %, one meaningful thing)
    - transition in
    - which word triggers each reveal or SFX
D4. **The first frame** must work as a thumbnail and as a scroll-stopper: strongest contrast, the hook object
    large, motion within 0.3 s.
D5. **Characters act.** Every shot with a character uses at least one rig motion (look, breathe, hand) timed to
    the words.
D6. Previews: `render.py --sheet`, then `--stills` at the hook, mid-hook, every impact and the cliffhanger. View
    them at 100%. Fix. Repeat.
D7. **Sound mix:** `scripts/mix.py` (see section 9 for music choice). Every SFX lettering, transition and impact
    has a sound. The voice is always on top: music ducked about 10-14 dB under speech.
D8. **Full render:** `NOIR_PROCS=10 python engine/render.py <dir>`.

## 7. PHASE E: QA (never skip)

E1. Run `scripts/qa.py <dir>`. Every line must PASS:
    - 1080x1920
    - 30 fps CFR
    - H.264 High yuv420p
    - BT.709
    - AAC
    - -14 LUFS ±1
    - ≤ -1 dBTP
    - real timestamps
    - accent ≤ 8 %
    - length 25-30 s (never over 30 s)
    - size ≤ 60 MB (add this check if missing)
E2. **Acceptance test:** open the pulled frames at 100%. Reject if any frame shows:
    - flat vector look or uniform strokes
    - smooth digital gradients outside light/smoke
    - stair-stepping
    - mushy halftone
    - text outside the safe zone (x 60-1020, y 250-1470)
    - inconsistent characters
    - a lifeless or empty shot
    - a generic transition
    - a caption covering the focal point
    - a crude close-up prop or hand
E3. **Sync:** check start, middle and end. The word highlight must land within 1 frame of the voice, and every
    SFX on its word.
E4. **Spelling:** captions against `TTS_TEXT` + `DISPLAY`. Zero errors.
E5. **Hook test:** watch only the first 3 s. Would a stranger stop scrolling? If not, change the first shot.
E6. Fix everything yourself and re-run QA. Only a fully passing video is shown to the user.

## 8. PHASE F: Packaging and delivery

F1. **Thumbnails:** `scripts/thumbs.py`, 3 options, 1080x1920.
    - Headline ≤ 6 words, ends with "?", one accent word, matches the frame shown.
    - The frame is the peak moment or the strongest silhouette, cropped in; never a calm wide shot.
    - Also export 1280x720 crops when 16:9 arrives.
F2. **post.md**, with copy-paste blocks:
    - **YouTube Shorts:** title ≤ 60 characters (curiosity gap, no clickbait lies), 2-3 line description with
      "Part N of M", series playlist line, 3-5 hashtags incl. #Shorts.
    - **Instagram Reels:** first line = hook, 2-4 lines, "Part N+1 drops <when>", 4-6 hashtags, plus the
      in-app music pick (title, artist, start time) from the audio library.
    - TikTok and X lines as optional extras.
    - Pinned comment idea (a question that invites theories).
    - Credits line for any credited audio.
F3. `scripts/deliver.py <dir>` copies everything into `deliverables/` and checks the size.
F4. **GATE 3.** Show the video, thumbnails and post copy. Stop. Post only after an explicit yes, one platform at a
    time, and report the links.

## 9. Audio library (Sound Designer)

9.1 `assets/audio/library.json` is the single source. Every entry has licence + usage (`bake` or `platform`).
9.2 **Trend research** (every new story, and at least monthly):
    - Find what is trending now, what trended in the last month, and what is rising, in Reels/Shorts niches:
      noir, mystery, true crime, horror storytime, dark jazz, dark ambient, cinematic tension.
    - Record title, artist, trend window, platforms, date, and why it fits (mood, BPM, drop timing).
    - Prefer tracks by strong artists that fit noir: dark jazz, trip-hop, slowed cinematic, minimal piano.
9.3 Commercial or trending tracks → `usage: platform`. post.md tells the user exactly which track and start time
    to add in-app (Instagram's and YouTube's licensed libraries). Keep our baked mix music-light (voice + SFX +
    ambience + an own or licensed bed) so the in-app track sits on top cleanly.
9.4 **Baked beds** come only from licensed sources with the licence recorded: our own synth beds, subscription
    libraries the user holds a licence for (record which), or CC0/CC-BY with credit.
9.5 **SFX:** extend `SOUND_FOR` in `mix.py` whenever new lettering appears. Every on-screen event has a sound.
    Grow a noir SFX set (rain variants, thunder, typewriter, match strike, lighter, footsteps on wet stone,
    door creak, phone ring variants, elevator, car pass, siren in the distance, jazz-club murmur) from licensed
    or own recordings.

## 10. Self-improvement loop (every story)

10.1 After Gate 3, or whenever the user gives feedback: paste it verbatim into `memory/feedback_log.md`.
10.2 Turn each point into a rule in `memory/LEARNINGS.md`, then into code, bible, registry or prompt changes, so it
     is applied automatically next time. Note in LEARNINGS which file changed.
10.3 Update `assets/registry.json` quality scores and `used_in`. Anything below 4 goes on the next story's
     upgrade list.
10.4 If analytics are shared (retention graph, views, swipe-away rate), log them per part in
     `memory/performance.md`, find what correlates with retention (hook type, first-shot type, length, music),
     and adjust B3 hook patterns and pacing.
10.5 Commit the skill changes to git with a clear message (no secrets, nothing from `references/private/`). Push
     only when the user asks.

## 11. Definition of done (per part)

- [ ] Gate 1 approved script (`script.md`, scored ≥ 4 on every item)
- [ ] Gate 2 approved voice (`audio/voice.json`, `data/words.json`)
- [ ] QA all PASS + acceptance test passed at 100% + size ≤ 60 MB
- [ ] 3 thumbnails, post.md for YT + IG (+ TikTok/X extras), SRT
- [ ] `deliverables/` filled, in `Desktop/Noir Animation/<series>/part-N/`
- [ ] At least 2 new or refined assets added to the registry and the sheets regenerated
- [ ] LEARNINGS + feedback_log updated
- [ ] Gate 3 approval before any posting

## 12. Roadmap (current state → target)

| Area | Now (2026-12-02) | Target |
|---|---|---|
| Engine | halftone, rough ink, boil, light-as-dots, occlusion, 6 layouts, 5 transitions, impacts, captions, SRT | brush pressure model, line screens, mezzotint fog, reflections, page-turn/iris/match cuts |
| Characters | 2 silhouette rigs, simple hand | full layered rigs + motion library + hand rig + 3 close-up face treatments |
| Props | 13 (registry quality 2-4) | 40+, all ≥ 4 |
| Audio | synth rain/drone + library one-shots + ducked bed | noir SFX set, licensed beds, trend-tracked platform picks |
| Size | ~50 MB per minute (static grain, CRF 18 + 7M cap) | same or better, SSIM ≥ 0.95 |
| Formats | 9:16 | 9:16 + 16:9 layouts (`layouts_16x9.py`) |
| Memory | LEARNINGS, feedback_log, registry | + performance.md analytics loop |
