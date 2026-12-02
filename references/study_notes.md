# Study notes → numbers (Section 5.0)

Principles only. No artwork, character, panel, logo or brand is copied. The numbers in `style_bible.json` come from
these notes, and the test-frame comparison loop below them.

## Sources consulted (2026-12-02)
- Low-key lighting / chiaroscuro: https://en.wikipedia.org/wiki/Low-key_lighting ; https://www.studiobinder.com/blog/what-is-low-key-lighting ;
  https://www.premiumbeat.com/blog/lighting-for-film-noir/ ; https://nofilmschool.com/2016/05/film-noir-budget ;
  https://www.backstage.com/magazine/article/what-is-chiaroscuro-lighting-75541/
- Comic inking, spotting blacks, feathering, line weight: https://comicskingdom.com/trending/blog/2024/08/05/do-you-speak-comics-part-3-black-ink-white-paper ;
  https://cmerritthoughton.substack.com/p/art-inking-thinking-in-tones-drawing ; https://www.tomrichmond.com/inking-tutorial-part-ii/22/08/2006/ ;
  https://cannonhillcomics.substack.com/p/expressionism-in-comics ; https://jimshooter.com/2011/05/inking-ran.html/
- Halftone / Ben-Day / screen angles / lpi: https://wikipedia.com/wiki/Halftone ; https://printwiki.org/Screen_Angles ;
  https://legionofandy.com/2016/08/26/ben-day-dots-part-8-1930s-to-1950s-the-golden-age-of-comics/ ; https://www.rit.edu/ipi/dp3/illustrated-glossary-dot-patterns

Limitation, stated honestly: I read text sources and descriptions. I did **not** examine copyrighted comic pages at
100% or 200% zoom. The "zoom study" was done on our own renders against the principles below, and the stills were
judged at 100%. To study specific reference images closely, put them in `references/private/` (never published)
and run the comparison step again.

## Observations → parameters
| Observation (principle) | Parameter (style_bible.json) |
|---|---|
| Noir lighting is low-key: one small, hard key light, ratio ≥ 8:1, light only what the audience should see | `lighting.keys_per_shot = 1`; tone fills drop to solid black (`solid_black_below_tone .07`); black share target 40-60 % |
| Signature motifs: venetian-blind and window-grille shadows, long diagonal cast shadows, rim light on one edge | `Buf.blinds(cast=quad)`, `Buf.rim(light)` draws only on the outline segments that face the key light |
| Spotted blacks: large solid black shapes placed with intent carry depth and mood, and are laid down first | Scenes paint solid black silhouettes before any line work; hatching only at the shadow edges |
| Contour weight is heavier on the shadow side; foreground lines heavier than background | `line.shadow_side_boost 1.6` (stroke `bias`), hero 0.65 % H, secondary 0.32 %, hatch 0.12 % |
| Feathering: strokes thin at one or both ends; "dead weight" (uniform) lines read as mechanical | `end_taper_min .25` plus ±22 % width noise along every stroke |
| Brush edges are not clean vectors: slight breakup, pooling where strokes meet | `edge_noise_px .9`, ink pools at polyline joints, spatter 0-6 per shot |
| Hand-inked art "boils" when animated | jitter reseeded at `boil_fps 12`, amplitude 0.7 px |
| Halftone screens sit at 45° to hide the grid; letterpress/newsprint ran about 55-85 lpi | 45° cosine spot-dot screen; pitch 12 px bg / 9 px fg at 1080 w (≈ the coarse newsprint look on a phone screen) |
| Ben-Day comic dots: mid-tones are dot density, not smooth grey | every mid-tone, light shaft included, passes through the halftone (light lightens tone *before* screening) |
| Colour plates in cheap print drift against the key plate | accent plate offset (2, 1) px, constant across the video |
| Expressionist space: tilted, deep perspectives and oversized shadows | one-point corridors, 4 parallax layers (0.2 / 0.5 / 1.0 / 1.4), long skewed shadow figures |

## Comparison loop (5.0 step 5), what changed after the first test frames
1. **v1 looked flat and digital.** Light shafts were smooth additive gradients that washed out black props (the
   phone vanished). Fix: light is now converted to tone and screened (beams print as dots), and the smooth glow
   dropped to 0.55 × opacity.
2. **v1 light passed through solid objects.** Fix: solid fills occlude any light or rain painted behind them
   (painter's order), so silhouettes stay pure black against lit walls.
3. **The focal point clashed with the caption band.** Fix: the hero props moved above y = 1100. The rule is now in SKILL.md.
4. **The film scratch was a full-height line** that read as a rendering bug. Fix: short, faint, random scratches.
5. **Panels went blank** because local and global time were mixed. Fix: draw functions always get global time.
Still open (next pass): richer interior line work on the characters at large scales (close-ups expose the polygon
construction), and per-character facial planes for extreme close-ups.
