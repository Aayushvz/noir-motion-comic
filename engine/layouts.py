"""Panel layout templates (a)-(f). Page coords; gutter/border from the style bible.
Each takes the Page, time t, panel draw fns (buf, t) and reveal amounts (0..1, eased inside)."""
from noir import W, H, PN, ease_out

G = PN['gutter_px']
X0, X1, Y0, Y1 = 34, W - 34, 96, H - 96          # page live area (art may bleed into UI zones)


def full(page, fn, t):                               # (a) full-bleed single
    page.full(fn, t)


def stack2(page, fns, t, split=.5, rev=(1, 1), slide=((0, -80), (0, 80)), seed=10):   # (b)
    ym = Y0 + (Y1 - Y0 - G) * split
    rects = [[X0, Y0, X1, ym], [X0, ym + G, X1, Y1]]
    for i, (r, f) in enumerate(zip(rects, fns)):
        page.panel(r, f, t, rev[i], slide[i], seed=seed + i)


def stack3(page, fns, t, ratios=(.27, .46, .27), rev=(1, 1, 1), seed=20):              # (c) middle tallest
    hh = Y1 - Y0 - 2 * G
    y = Y0
    for i, (f, r) in enumerate(zip(fns, ratios)):
        y2 = y + hh * r
        page.panel([X0, y, X1, y2], f, t, rev[i], ((-90, 0), (90, 0), (-90, 0))[i], seed=seed + i)
        y = y2 + G


def diagonal(page, fns, t, ya=.62, yb=.42, rev=(1, 1), seed=30):                       # (d)
    a = Y0 + (Y1 - Y0) * ya
    b = Y0 + (Y1 - Y0) * yb
    top = [(X0, Y0), (X1, Y0), (X1, b - G / 2), (X0, a - G / 2)]
    bot = [(X0, a + G / 2), (X1, b + G / 2), (X1, Y1), (X0, Y1)]
    page.panel(top, fns[0], t, rev[0], (0, -70), seed=seed)
    page.panel(bot, fns[1], t, rev[1], (0, 70), seed=seed + 1)


def inset(page, fns, t, rect=(600, 300, 1000, 700), rev=1.0, seed=40):                  # (e)
    page.full(fns[0], t)
    if rev > 0:
        page.panel(list(rect), fns[1], t, rev, (60, -40), seed=seed)


def burst(page, fn, t, overlay=None, rect=(X0 + 40, 330, X1 - 40, 1240), seed=50):      # (f) art breaks the border
    page.rect(0, 0, W, H, 18, rough=0)
    page.panel(list(rect), fn, t, 1.0, (0, 0), seed=seed)
    if overlay:
        overlay(page, t)
