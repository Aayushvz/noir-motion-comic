# Noir Motion Comic: a Claude Code skill

Code-built (Python + numpy + PIL + ffmpeg) **noir motion-comic** shorts: 9:16, 30 s max per part, 3-4 part
stories, ElevenLabs narration synced word by word, burned-in captions, comic SFX, halftone print look.

![reference sheet](references/reference_sheet.png)

## Install
```bash
git clone https://github.com/<you>/noir-motion-comic ~/.claude/skills/noir-motion-comic
pip install numpy pillow scipy      # + ffmpeg on PATH
```
Then, in Claude Code: *"read ~/.claude/skills/noir-motion-comic/PROMPT.md and execute it"* to train it, or just give a
story idea ("noir story about a night clerk and a room that calls the front desk") to make a series.

## Files
| path | what |
|---|---|
| `PROMPT.md` | the master prompt: training, story craft, agents, gates, QA, delivery, self-improvement |
| `SKILL.md` | the skill entry point Claude loads |
| `engine/` | `noir.py` (ink, halftone, light, compositing, captions, SFX), `props.py` (rigs, props, environments), `layouts.py`, `render.py`, `paths.py` |
| `scripts/` | `new_story.py`, `tts.py` (ElevenLabs + timestamps), `mix.py` (-14 LUFS), `qa.py`, `thumbs.py`, `deliver.py`, `style_sheet.py` |
| `references/` | `style_bible.json` (all numbers), study notes, reference + character sheets |
| `assets/` | `registry.json` (every visual asset + quality score), `audio/library.json` (licensed/trending music) |
| `memory/` | `LEARNINGS.md` + `feedback_log.md`: the skill's self-improvement memory |
| `examples/room-409/` | worked demo: story.py, script, post copy, contact sheet, thumbnails |

Stories render to `Desktop/Noir Animation/<series>/part-N/` (set `NOIR_HOME` to change).
The ElevenLabs key is read only from `ELEVENLABS_API_KEY`. Never commit it.

Fonts (Anton, Bangers, Oswald, Caveat) are Google Fonts under the SIL Open Font License.
Sound one-shots come from a separate local library and are not included. `mix.py` synthesises the rain bed,
drone and phone ring itself.
