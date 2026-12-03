# LEARNINGS: the skill's long-term memory

Read this before every story. After every feedback round, add the lesson here as a short rule with the date and
the story it came from, then change the code, bible or registry so the lesson is applied automatically. A rule
that lives only here is not finished. Newest at the top.

## 2026-12-02 · room-409 part 1 (demo)
- File size: animated per-pixel paper grain tripled the bitrate (149 MB vs 48 MB per 66 s). Grain is now static,
  and the encode is CRF 18 slow with maxrate 7M. Target: ≤ 60 MB per video.
- Light must be halftoned (printed as dots). Smooth additive light looked digital and washed out black props.
- Solid shapes occlude light painted behind them. Draw glows first, then the subject.
- Keep focal points above y about 1100. Captions own the 1150-1400 band.
- Close-ups expose crude rigs: hands, the clerk's face planes and key tags need more refinement (registry
  quality < 4).
- Thumbnail headline must match the frame (thumb 2 asked about a name while showing the date).
- User liked the overall look ("it looks good"). Wants: deeper references, refined animation of keys and people,
  catchier hooks, 3-4 part stories, good music, ≤ 60 MB files, outputs in Desktop/Noir Animation.

## 2026-12-03 user rule: 30 s max per part
- Every part is ~30 s max (user, 2026-12-03). Sawyer (ElevenLabs) reads ~2.3 words/s incl. pauses at speed 0.95,
  ~2.4 at 1.0: write 65-72 words. One beat per part: hook, one escalation, one cliffhanger. The "Part two" teaser
  goes on the end card (text), not in the narration. Longer arcs = more parts, not longer parts.

## 2026-12-03 Six Chambers P1 approved
- User delivery spec: ffmpeg 2-pass, 1080x1920, 30 fps, 12 Mbps video (single-pass ABR undershoots to ~10.7), -14 LUFS. Chose thumb 1 (lit eye under the brim, face at the peak).

## 2026-12-03 Six Chambers P2 build
- Thin strokes on the 'tone' layer vanish after halftone: draw small dark props (holders, sticks) as filled polygons.
- Low-contrast props on brick: keep the prop body <= 15 tone when the wall is ~60.
- 2-pass x264 at -b:v 12M undershoots on calm shots (11.3); target 12.7M / maxrate 15M to land ~12.0.
- thumbs.py PART badge now follows the folder (part-N) unless story.py sets PART_LABEL.
