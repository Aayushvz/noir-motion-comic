"""Collect the deliverables of a rendered part into <story>/deliverables/ and check sizes.
    python deliver.py <story_dir>
Copies final.mp4 (renamed <series>-part-N.mp4), .srt, thumb_1..3.jpg, script.md, post.md; warns if mp4 > 60 MB."""
import os, shutil, sys
d = os.path.abspath(sys.argv[1])
series, part = os.path.basename(os.path.dirname(d)), os.path.basename(d)
out = os.path.join(d, 'deliverables'); os.makedirs(out, exist_ok=True)
pairs = [('renders/final.mp4', f'{series}-{part}.mp4'), ('renders/final.srt', f'{series}-{part}.srt'),
         ('renders/thumb_1.jpg', 'thumb_1.jpg'), ('renders/thumb_2.jpg', 'thumb_2.jpg'), ('renders/thumb_3.jpg', 'thumb_3.jpg'),
         ('script.md', 'script.md'), ('post.md', 'post.md')]
for a, b in pairs:
    p = os.path.join(d, a)
    if os.path.exists(p):
        shutil.copy(p, os.path.join(out, b)); print('  ok ', b)
    else:
        print('  MISSING', a)
mp4 = os.path.join(out, f'{series}-{part}.mp4')
if os.path.exists(mp4):
    mb = os.path.getsize(mp4) / 1e6
    print(f'  size {mb:.1f} MB', '(OVER 60 MB: lower crf/maxrate or check for animated noise)' if mb > 60 else '')
