"""3 thumbnail options: python thumbs.py <proj> "t1,t2,t3" "HEADLINE ONE?|HEADLINE TWO?|HEADLINE THREE?" [zoom]
Renders the frame at each time without captions, punches in on the peak, adds a hand-lettered headline
(ends in '?', <= 6 words, one *accent* word) and a PART badge. Writes <proj>/renders/thumb_N.jpg."""
import os, sys, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import noir as N, render as R
from PIL import Image, ImageDraw

proj = os.path.abspath(sys.argv[1])
ts = [float(x) for x in sys.argv[2].split(',')]
heads = sys.argv[3].split('|')
zoom = float(sys.argv[4]) if len(sys.argv) > 4 else 1.12
m, words, tl, shots, groups, est = R.load_project(proj)
os.makedirs(os.path.join(proj, 'renders'), exist_ok=True)
for i, (t, h) in enumerate(zip(ts, heads)):
    fi = int(t * N.FPS)
    s = shots[R.shot_at(shots, t)]
    img = R.render_shot_frame(m, s, t, fi)
    w2, h2 = int(N.W * zoom), int(N.H * zoom)
    img = img.resize((w2, h2), Image.LANCZOS).crop(((w2 - N.W) // 2, int((h2 - N.H) * .35), (w2 - N.W) // 2 + N.W, int((h2 - N.H) * .35) + N.H))
    words_ = h.split()
    f = N._font('Anton', 128)
    d = ImageDraw.Draw(img)
    lines, cur = [], ''
    for w in words_:
        test = (cur + ' ' + w).strip()
        if f.getlength(test.replace('*', '')) > 900 and cur:
            lines.append(cur); cur = w
        else:
            cur = test
    lines.append(cur)
    y = 330
    acc = tuple(int(c) for c in N.ACCENTS[m.ACCENT])
    for ln in lines:
        x = N.W / 2 - f.getlength(ln.replace('*', '')) / 2
        for w in ln.split():
            col = acc if w.startswith('*') else (241, 237, 228)
            w = w.replace('*', '')
            d.text((x + 9, y + 9), w, font=f, fill=(10, 10, 12), stroke_width=9, stroke_fill=(10, 10, 12))
            d.text((x, y), w, font=f, fill=col, stroke_width=9, stroke_fill=(10, 10, 12))
            x += f.getlength(w + ' ')
        y += 140
    img = N.caption_box(img, getattr(m, 'PART_LABEL', None) or 'PART ' + (re.search(r'part-(\d+)', proj.replace('\\', '/')) or re.search('(1)', '1')).group(1), 540, 1380, 44)
    p = os.path.join(proj, 'renders', f'thumb_{i + 1}.jpg')
    img.save(p, quality=93)
    print(p)
