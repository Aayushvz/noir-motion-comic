"""Regenerate references/reference_sheet.png and references/character_sheet.png from the live engine,
so the sheets always show what the code actually draws."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import noir as N  # noqa: E402
import props as P  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

REF = os.path.join(N.SKILL, 'references')


def label(img, xy, s, size=30, fill=(241, 237, 228)):
    ImageDraw.Draw(img).text(xy, s, font=N._font('Oswald', size), fill=fill)


def reference_sheet():
    p = N.Page(0.0)
    p.rect(0, 0, N.W, N.H, 18, rough=0)

    def tones(b, t):  # halftone ramp, coarse (bg) vs fine (fg)
        for i in range(9):
            b.rect(i * b.w / 9, 0, (i + 1) * b.w / 9, b.h / 2, int(i * 255 / 8), rough=0)
            b.rect(i * b.w / 9, b.h / 2, (i + 1) * b.w / 9, b.h, int(i * 255 / 8), rough=0, fg=True)
    p.panel([40, 120, 1040, 330], tones, 0)

    def lines(b, t):
        b.rect(0, 0, b.w, b.h, 245, rough=0)
        for k, (w, nm) in enumerate(((N.HERO, 'hero'), (N.SEC, 'secondary'), (N.HATCH, 'hatch'))):
            y = 50 + k * 70
            b.stroke([(40, y), (300, y - 20), (560, y + 10)], w, 3 + k, bias=.5)
        b.hatch([(640, 20), (950, 20), (950, 230), (640, 230)], seed=4)
        b.hatch([(640, 120), (950, 120), (950, 230), (640, 230)], seed=5, cross=True)
        b.spatter(870, 60, 8, 30, 6, size=4)
    p.panel([40, 360, 1040, 610], lines, 0)

    def light(b, t):
        b.rect(0, 0, b.w, b.h, 60, rough=0)
        b.blinds(0, 0, 0, 0, 8, .5, cast=[(0, 20), (520, -20), (620, 380), (40, 420)], val=240, blur=3)
        P.clerk_bust(b, 760, 430, .95, 0, 0, (-1, -.3))
        b.ell(300, 200, 26, None, 255, 'acc', .3)
        b.glow(300, 200, 200, 200)
    p.panel([40, 640, 1040, 1070], light, 0)

    for i, (k, v) in enumerate(N.ACCENTS.items()):
        p.rect(60 + i * 330, 1110, 340 + i * 330, 1190, 255, 'acc' if k == 'amber' else 'tone', rough=.5)

    def layouts(b, t):
        b.rect(0, 0, b.w, b.h, 230, rough=0)
        names = ['a full', 'b stack2', 'c stack3', 'd diagonal', 'e inset', 'f burst']
        for i in range(6):
            x = 20 + i * 160
            b.rect(x, 20, x + 140, 250, 30, rough=.3)
            g = 6
            if i == 1:
                b.rect(x, 132, x + 140, 132 + g, 230, rough=0)
            if i == 2:
                b.rect(x, 80, x + 140, 80 + g, 230, rough=0); b.rect(x, 190, x + 140, 190 + g, 230, rough=0)
            if i == 3:
                b.fill([(x, 160), (x + 140, 110), (x + 140, 116), (x, 166)], 230, rough=0)
            if i == 4:
                b.rect(x + 80, 40, x + 130, 100, 200, rough=0)
            if i == 5:
                b.rect(x, 20, x + 140, 250, 10, rough=0); b.rect(x + 15, 60, x + 125, 200, 200, rough=0)
                b.ell(x + 70, 130, 80, 30, 0, 'tone', .3)
            b.text((x + 70, 275), names[i], 20, 'Oswald')
    p.panel([40, 1230, 1040, 1530], layouts, 0)
    img = N.compose(p, 'amber', 0)
    img = N.sfx(img, 'CRACK!', 300, 1640, .5, 120, -8)
    img = N.sfx(img, 'THUD', 760, 1640, .5, 120, 6, 'accent')
    for (x, y, s) in ((60, 70, 'HALFTONE  45deg  bg pitch 12 / fg 9 px'), (60, 335, 'INK  hero 0.65% H  /  secondary 0.32%  /  hatch 0.12%  + 45/135 hatching'),
                      (60, 615, 'LIGHT  one hard key, blind shadows, rim on one edge, 40-60% black'),
                      (60, 1080, 'INK #0A0A0C  PAPER #F1EDE4  ACCENTS  blood #B3121B  amber #D9A21B  teal #1E6F78  (<= 8% of frame)'),
                      (60, 1200, 'PANELS  gutter 20  border 7  cut corners 3-9 px  never the same template twice'),
                      (60, 1760, 'SUBTITLES Anton 70 / 6px outline / hard shadow / active word in accent  -  SFX Bangers, 3-12deg, 8% pop')):
        label(img, (x, y), s, 24)
    img = N.subtitles(img, [[{'text': 'NOBODY', 'start': 0, 'end': .4}, {'text': 'HAD', 'start': .4, 'end': .6}, {'text': 'SLEPT', 'start': .6, 'end': 1}]], .2, 'amber', cy=1850)
    img.save(os.path.join(REF, 'reference_sheet.png'))


def character_sheet():
    p = N.Page(0.0)
    p.rect(0, 0, N.W, N.H, 225, rough=0)

    def clerk(b, t):
        b.rect(0, 0, b.w, b.h, 70, rough=0)
        P.clerk_bust(b, 260, 720, 1.6, 0, 0, (-1, -.3))
        P.clerk_bust(b, 760, 720, 1.6, 0, .12, (1, -.3), flip=True)
    p.panel([40, 120, 1040, 900], clerk, 0)

    def guest(b, t):
        b.rect(0, 0, b.w, b.h, 150, rough=0)
        P.guest(b, 260, 620, 1.05, 0, 1, 0, (1, -.3))
        P.guest(b, 720, 640, 1.05, 0, 1, 30, rim=False, skew=-.35, stretch=1.2)
    p.panel([40, 930, 1040, 1800], guest, 0)
    img = N.compose(p, 'amber', 0)
    label(img, (60, 60), 'WALTER CRANE - night clerk. Slick hair, round wire glasses (the one glint), vest. Profile only.', 22, (10, 10, 12))
    label(img, (60, 1810), 'THE GUEST - wide-brim fedora, long coat, collar up. Never a face: silhouette or cast shadow.', 22, (10, 10, 12))
    img.save(os.path.join(REF, 'character_sheet.png'))


if __name__ == '__main__':
    reference_sheet(); character_sheet()
    print('sheets written to', REF)
