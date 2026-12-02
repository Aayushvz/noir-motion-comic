"""Create a story folder:  python new_story.py "Room 409" [part] [--from <previous part dir>]
Layout:  Noir Animation/<series>/part-N/{story.py, script.md, audio/, data/, renders/, review/, deliverables/, feedback.md}
Later parts copy story.py from the previous part so ACCENT, characters, voice and props stay identical."""
import os, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
from paths import story_dir, NOIR_HOME  # noqa: E402

series = sys.argv[1]
part = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 1
d = story_dir(series, part)
for sub in ('audio', 'data', 'renders', 'review', 'deliverables'):
    os.makedirs(os.path.join(d, sub), exist_ok=True)
src = sys.argv[sys.argv.index('--from') + 1] if '--from' in sys.argv else None
tpl = os.path.join(src, 'story.py') if src else os.path.join(os.path.dirname(__file__), '..', 'templates', 'story_template.py')
if not os.path.exists(os.path.join(d, 'story.py')):
    shutil.copy(tpl, os.path.join(d, 'story.py'))
if src and os.path.exists(os.path.join(src, 'audio', 'voice.json')):
    shutil.copy(os.path.join(src, 'audio', 'voice.json'), os.path.join(d, 'audio', 'voice.json'))
fb = os.path.join(d, 'feedback.md')
if not os.path.exists(fb):
    open(fb, 'w', encoding='utf-8').write(f'# Feedback: {series}, part {part}\n\n(The user writes notes here; Claude copies every lesson into memory/LEARNINGS.md)\n')
print(d)
