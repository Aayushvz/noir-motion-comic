"""Reusable noir prop + character library. All functions draw into a Buf (engine/noir.py) in local px.
Conventions: (x, y) = anchor, s = scale (1 = design size), t = time (s), seed = stable shape seed.
Light direction `L` is a unit-ish vector pointing FROM the subject TOWARD the key light (rim side)."""
import math
import numpy as np
from noir import (Buf, HERO, SEC, HATCH, circle, rot, xf, lerp, ease, clamp)

# =========================================================================================== CHARACTERS
# Character sheet (see references/character_sheet.png). Design units: neck base at (0,0), facing +x.
CLERK = {
    'name': 'Walter Crane, night clerk',
    'head': [(-40, -170), (-10, -195), (30, -198), (62, -182), (78, -160), (84, -135), (88, -122), (86, -112),
             (104, -92), (88, -84), (90, -76), (86, -70), (89, -64), (84, -48), (70, -36), (40, -30), (24, -18),
             (24, 0), (-18, 0), (-22, -40), (-48, -80), (-56, -120), (-50, -150)],
    'hair': [(-54, -138), (-46, -182), (-10, -206), (38, -207), (72, -190), (88, -160), (66, -170), (24, -178),
             (-18, -170), (-40, -140)],
    'torso': [(-18, -4), (-110, 26), (-150, 80), (-170, 340), (160, 340), (150, 90), (108, 28), (26, -4)],
    'lens': (78, -118, 15),
}

GUEST = {  # tall stranger: wide-brim fedora + long coat, never shows a face
    'brim': (0, -330, 120, 22),
    'crown': [(-62, -336), (-56, -392), (-30, -414), (0, -404), (30, -414), (56, -392), (62, -336)],
    'head': [(-44, -330), (-40, -280), (-20, -258), (20, -258), (40, -280), (44, -330)],
    'coat': [(-40, -262), (-120, -228), (-150, -150), (-160, 40), (-176, 250), (-120, 262), (-60, 250), (-40, 120),
             (40, 120), (60, 250), (120, 262), (176, 250), (160, 40), (150, -150), (120, -228), (40, -262)],
    'collar': [(-40, -262), (-70, -300), (-20, -250), (0, -220), (20, -250), (70, -300), (40, -262)],
    'legs': [(-60, 250), (-70, 420), (-28, 420), (-18, 255), (18, 255), (28, 420), (70, 420), (60, 250)],
}


def _part(pts, x, y, s, ang=0, pivot=(0, 0), flip=False):
    P = [(-px if flip else px, py) for px, py in pts]
    pv = (-pivot[0] if flip else pivot[0], pivot[1])
    return xf(P, x, y, s, -ang if flip else ang, pv)


def clerk_bust(b, x, y, s=1.0, t=0.0, head_turn=0.0, L=(-1, -0.2), flip=False, glint=True, seed=11,
               receiver=False, breath=True, tone=0):
    """Head-and-shoulders profile silhouette with rim light on the key side; face hidden in shadow."""
    by = y + (math.sin(t * 2.1) * 2.5 * s if breath else 0)
    neck = (0, -10)
    torso = _part(CLERK['torso'], x, by, s, flip=flip)
    head = _part(CLERK['head'], x, by, s, head_turn, neck, flip)
    hair = _part(CLERK['hair'], x, by, s, head_turn, neck, flip)
    b.fill(torso, tone, seed=seed)
    b.fill(head, tone, seed=seed + 1)
    b.fill(hair, tone, seed=seed + 2)
    # vest V / collar / garter in secondary weight
    sx = -1 if flip else 1
    b.stroke(_part([(-10, 10), (-40, 120), (-20, 240)], x, by, s, flip=flip), SEC * s, seed + 3, 'fx', 120)
    b.stroke(_part([(30, 4), (10, 90)], x, by, s, flip=flip), SEC * .7 * s, seed + 4, 'fx', 90)
    Lx = L[0] * (-1 if flip else 1) * sx
    b.rim(torso, (L[0], L[1]), 3.2 * s, seed + 5)
    b.rim(head, (L[0], L[1]), 3.4 * s, seed + 6)
    b.rim(hair, (L[0], L[1]), 2.6 * s, seed + 7)
    if glint:  # glasses lens catches the key light: the one bright shape on the face
        lx, ly, lr = CLERK['lens']
        cx, cy = _part([(lx, ly)], x, by, s, head_turn, neck, flip)[0]
        b.ell(cx, cy, lr * s, lr * s * .82, 255, 'fx', .4, seed + 8)
        b.stroke(circle(cx, cy, lr * s, lr * s * .82), 2.2 * s, seed + 9, 'ink', closed=True)
        ex, ey = _part([(8, -118)], x, by, s, head_turn, neck, flip)[0]
        b.stroke([(cx - lr * s * (1 if not flip else -1), cy), (ex, ey)], 2.0 * s, seed + 10, 'fx', 200, rough=.4)
    if receiver:
        rx, ry = _part([(6, -110)], x, by, s, head_turn, neck, flip)[0]
        receiver_shape(b, rx, ry + 10 * s, s * 1.1, ang=1.25 * (-1 if flip else 1), seed=seed + 12)
        b.fill(_part([(-90, 120), (-40, 40), (10, -60), (40, -40), (-10, 70), (-50, 160)], x, by, s, flip=flip), tone, seed=seed + 13)
    return head


def guest(b, x, y, s=1.0, t=0.0, sway=0.0, tone=0, L=(1, -0.3), rim=True, seed=21, skew=0.0, stretch=1.0):
    """The stranger. skew/stretch let the same silhouette become a long cast shadow."""
    def tf(P):
        out = []
        for px, py in P:
            px2 = px + skew * py
            out.append((x + px2 * s, y + py * s * stretch))
        return out
    sw = math.sin(t * 1.3) * 4 * sway
    coat = [(px + (sw if py > 100 else 0), py) for px, py in GUEST['coat']]
    for nm, P in (('legs', GUEST['legs']), ('coat', coat), ('collar', GUEST['collar']), ('head', GUEST['head']), ('crown', GUEST['crown'])):
        b.fill(tf(P), tone, seed=seed + hash(nm) % 97)
    bx, byy, rx, ry = GUEST['brim']
    brim = [(bx + rx * math.cos(a), byy + ry * math.sin(a)) for a in np.linspace(0, 6.283, 40)]
    b.fill(tf(brim), tone, seed=seed + 5)
    if rim:
        b.rim(tf(coat), L, 3 * s, seed + 6)
        b.rim(tf(brim), L, 2.6 * s, seed + 7)


def hand(b, x, y, s=1.0, ang=0.0, tone=0, L=(-1, -0.4), seed=31, grip=True):
    """a gripping hand (back of hand toward camera) built from palm + 4 finger capsules + thumb."""
    parts = []
    palm = [(-50, -40), (40, -46), (56, 10), (44, 60), (-30, 66), (-58, 20)]
    parts.append(palm)
    for i in range(4):
        fx0 = -40 + i * 26
        ln = 70 - abs(i - 1.3) * 10
        curl = 30 if grip else 0
        parts.append([(fx0 - 11, -38), (fx0 + 11, -42), (fx0 + 14 + curl * .2, -38 - ln * .6), (fx0 + 8 + curl, -36 - ln),
                      (fx0 - 6 + curl, -40 - ln), (fx0 - 13, -38 - ln * .5)])
    parts.append([(-50, 10), (-90, -10), (-110, -40), (-96, -54), (-70, -36), (-40, -20)])
    for i, P in enumerate(parts):
        Q = xf(P, x, y, s, ang)
        b.fill(Q, tone, seed=seed + i)
        b.rim(Q, L, 2.4 * s, seed + 10 + i, .45)
    b.fill(xf([(-46, 60), (40, 56), (46, 160), (-40, 170)], x, y, s, ang), tone, seed=seed + 9)  # cuff/wrist


# =========================================================================================== PROPS
def receiver_shape(b, x, y, s=1.0, ang=0.0, tone=0, seed=41, rim_L=None):
    P = [(-110, -10), (-100, -34), (-60, -38), (-40, -16), (40, -16), (60, -38), (100, -34), (110, -10), (96, 16),
         (60, 18), (40, 4), (-40, 4), (-60, 18), (-96, 16)]
    Q = xf(P, x, y, s, ang)
    b.fill(Q, tone, seed=seed)
    if rim_L:
        b.rim(Q, rim_L, 2.8 * s, seed + 1)
    return Q


def desk_phone(b, x, y, s=1.0, t=0.0, ring=0.0, lifted=0.0, L=(-1, -0.5), seed=51, accent_lamp=False):
    """1940s cradle desk phone. ring>0 makes the receiver rattle (synced by caller)."""
    base = [(-150, 0), (-120, -120), (-70, -150), (70, -150), (120, -120), (150, 0)]
    B = xf(base, x, y, s)
    b.fill(B, 0, seed=seed)
    b.rim(B, L, 3.5 * s, seed + 1)
    # dial: paper face with finger holes
    dx, dy, dr = x, y - 70 * s, 62 * s
    b.ell(dx, dy, dr, dr * .55, 60, 'tone', .6, seed + 2, fg=True)
    b.stroke(circle(dx, dy, dr, dr * .55), SEC * s, seed + 3, closed=True)
    for i in range(10):
        a = math.radians(200 + i * 24)
        hx, hy = dx + dr * .72 * math.cos(a), dy + dr * .72 * .55 * math.sin(a)
        b.ell(hx, hy, 9 * s, 6 * s, 235, 'tone', .3, seed + 10 + i, fg=True)
        b.stroke(circle(hx, hy, 9 * s, 6 * s, 16), 1.6 * s, seed + 30 + i, closed=True)
    b.ell(dx, dy, 18 * s, 10 * s, 0, 'tone', .4, seed + 4)
    # cradle prongs
    for sx in (-1, 1):
        b.fill(xf([(sx * 70, -150), (sx * 96, -176), (sx * 112, -170), (sx * 92, -146)], x, y, s), 0, seed=seed + 5 + sx)
    jit = (math.sin(t * 95) * 5 + math.sin(t * 61) * 3) * ring
    lift = lifted * 260
    R = receiver_shape(b, x + jit * s + lifted * 40 * s, y - (182 + lift) * s - abs(jit) * s, s * 1.15,
                       math.radians(jit * .9 - lifted * 18), 0, seed + 8, L)
    if accent_lamp:
        b.ell(x + 120 * s, y - 30 * s, 11 * s, 11 * s, 255, 'acc', .3, seed + 9)
        b.glow(x + 120 * s, y - 30 * s, 60 * s, 160)
    # cord
    b.stroke([(x - 150 * s, y - 20 * s), (x - 210 * s, y + 30 * s), (x - 260 * s, y + 10 * s), (x - 330 * s, y + 70 * s)], SEC * s, seed + 7)
    return R


def wall_clock(b, x, y, r, hh, mm, t=0.0, seed=61, shadow_side=1):
    """clock face, hard shadow across one half (hatched), second hand ticking."""
    b.ell(x + 10, y + 14, r * 1.08, None, 0, 'tone', .6, seed)  # cast shadow on wall
    b.ell(x, y, r * 1.08, None, 0, 'tone', .5, seed + 1)
    b.ell(x, y, r * .96, None, 245, 'tone', .4, seed + 2, fg=True)
    for i in range(60):
        a = i / 60 * 2 * math.pi
        l = .16 if i % 5 == 0 else .06
        w = SEC * .9 if i % 5 == 0 else HATCH
        b.stroke([(x + r * .9 * math.sin(a), y - r * .9 * math.cos(a)), (x + r * (.9 - l) * math.sin(a), y - r * (.9 - l) * math.cos(a))], w, seed + 3 + i, taper=.6, rough=.3)
    ha = (hh % 12 + mm / 60) / 12 * 2 * math.pi
    ma = mm / 60 * 2 * math.pi
    sa = (int(t) % 60) / 60 * 2 * math.pi
    b.stroke([(x, y), (x + r * .5 * math.sin(ha), y - r * .5 * math.cos(ha))], HERO * 1.0, seed + 70, taper=.3)
    b.stroke([(x, y), (x + r * .78 * math.sin(ma), y - r * .78 * math.cos(ma))], SEC * 1.3, seed + 71, taper=.25)
    b.stroke([(x - r * .15 * math.sin(sa), y + r * .15 * math.cos(sa)), (x + r * .85 * math.sin(sa), y - r * .85 * math.cos(sa))], 2.2, seed + 72, 'acc', taper=.8, rough=0)
    b.ell(x, y, 8, None, 0, 'tone', 0)
    half = [(x + shadow_side * r * 1.1 * math.cos(a), y + r * 1.1 * math.sin(a)) for a in np.linspace(-1.3, 1.3, 20)]
    half = [(x - shadow_side * r * .15, y - r * 1.2)] + half + [(x - shadow_side * r * .15, y + r * 1.2)]
    b.hatch(half, 6, 45, HATCH, seed + 80)


def key(b, x, y, s=1.0, ang=0.0, tag=None, accent=False, seed=71, L=(-1, -0.4), tone=0):
    """hotel key on a ring + oval tag; tag text optional; accent=True puts the accent colour on the tag."""
    ring = circle(0, 0, 14, 14, 20)
    shaft = [(-4, 12), (4, 12), (4, 74), (14, 74), (14, 84), (4, 84), (4, 92), (12, 92), (12, 100), (-4, 104)]
    bow = circle(0, 26, 16, 14, 20)
    for i, P in enumerate((bow, shaft)):
        b.fill(xf(P, x, y, s, ang), tone, seed=seed + i)
    b.stroke(xf(ring, x, y, s, ang), 3 * s, seed + 3, closed=True)
    if tag is not None:
        tg = [(0, -10)] + [(26 * math.cos(a) * .9, -62 + 46 * math.sin(a)) for a in np.linspace(0, 6.283, 30)]
        T = xf(tg[1:], x, y, s, ang + .35)
        b.fill(T, 250, 'tone', .5, seed + 4, fg=True)
        if accent:
            b.fill(T, 255, 'acc', .5, seed + 4)
        b.stroke(T + [T[0]], 2.8 * s, seed + 5)
        cx, cy = xf([(0, -62)], x, y, s, ang + .35)[0]
        b.text((cx, cy), tag, 19 * s, 'Oswald', 'ink', 255, 'mm', -math.degrees(ang + .35) - 90)


def key_wall(b, x0, y0, cols, rows, cw, ch, t=0.0, missing=(), accent_cell=None, seed=81, tone_wall=150, labels=None):
    """pigeonhole/hook wall behind the desk. missing: cells with an empty hook. keys sway slightly."""
    W_, H_ = cols * cw, rows * ch
    b.rect(x0, y0, x0 + W_, y0 + H_, tone_wall, rough=.4, seed=seed)
    for r in range(rows):
        for c in range(cols):
            cx, cy = x0 + c * cw, y0 + r * ch
            b.rect(cx + 6, cy + 6, cx + cw - 6, cy + ch - 6, max(0, tone_wall - 90), rough=.5, seed=seed + r * 31 + c)
            b.stroke([(cx + 4, cy + ch - 4), (cx + cw - 4, cy + ch - 4)], SEC * .8, seed + 500 + r * 31 + c, rough=.6)
            hx, hy = cx + cw / 2, cy + 18
            b.stroke([(hx, hy), (hx, hy + 12), (hx + 6, hy + 16)], 3.2, seed + 900 + c + r * 31, rough=.3)
            idx = r * cols + c
            if idx in missing:
                continue
            sw = math.sin(t * 1.7 + idx) * .05
            lab = labels[idx] if labels else None
            key(b, hx, hy + 18, cw / 110, sw, lab, idx == accent_cell, seed + 1000 + idx)


def desk_lamp(b, x, y, s=1.0, on=1.0, seed=91, L=(0, -1)):
    """banker's lamp; returns the bulb point. on scales the glow."""
    b.fill(xf([(-80, 0), (80, 0), (60, -24), (-60, -24)], x, y, s), 0, seed=seed)
    b.stroke(xf([(0, -24), (6, -150)], x, y, s), HERO * s, seed + 1)
    shade = xf([(-120, -150), (120, -150), (90, -220), (-90, -220)], x, y, s)
    b.fill(shade, 0, seed=seed + 2)
    b.rim(shade, (0, -1), 3 * s, seed + 3)
    bx, by = x, y - 146 * s
    if on > 0:
        b.soft([(x - 118 * s, by), (x + 118 * s, by), (x + 420 * s, by + 520 * s), (x - 420 * s, by + 520 * s)], int(180 * on), 26 * s)
        b.ell(bx, by + 4 * s, 70 * s, 10 * s, 255, 'fx', .3, seed + 4)
    return bx, by


def ledger(b, x, y, w, h, t=0.0, lines=12, seed=101, last=None, last_fn=None, wet=0.0, ang=0.0):
    """open guest ledger: two pages, ruled lines, scribbled entries; `last` callback draws the final line."""
    gut = x + w / 2
    pg = [(x, y + 10), (gut, y), (x + w, y + 10), (x + w + 6, y + h), (gut, y + h - 14), (x - 6, y + h)]
    b.fill([(px + 14, py + 18) for px, py in pg], 0, seed=seed)
    b.fill(pg, 238, seed=seed + 1, fg=True)
    b.stroke(pg + [pg[0]], SEC, seed + 2)
    b.stroke([(gut, y), (gut, y + h - 14)], HERO * .8, seed + 3, taper=.5)
    b.hatch([(gut - 40, y), (gut, y), (gut, y + h - 14), (gut - 40, y + h - 10)], 5, 45, HATCH * .8, seed + 4)
    rng = np.random.default_rng(seed)
    lh = (h - 80) / lines
    for side in (0, 1):
        px0 = x + 30 + side * (w / 2)
        px1 = px0 + w / 2 - 60
        for i in range(lines):
            ly = y + 60 + i * lh
            b.stroke([(px0, ly), (px1, ly)], 1.4, seed + 10 + i + side * 50, rough=.3, taper=.8)
            if side == 0 or i < lines - 1:
                xs = px0 + 6
                while xs < px1 - 40 and rng.random() < .93:
                    ln = rng.uniform(30, 90)
                    pts = [(xs + k * ln / 8, ly - 10 - 6 * math.sin(k * 1.9 + rng.uniform(0, 3))) for k in range(9)]
                    b.stroke(pts, 1.8, seed + 200 + int(xs), rough=.5, taper=.4)
                    xs += ln + rng.uniform(10, 22)
    if last_fn:
        last_fn(b, x + w / 2 + 30, y + 60 + (lines - 1) * lh - 12, w / 2 - 60)


def switchboard(b, x0, y0, cols, rows, cw, ch, lit=None, t=0.0, seed=111, labels=None, flicker=True):
    """hotel PBX panel: label strip + jack + lamp per cell. lit = cell index lit in the accent colour."""
    b.rect(x0 - 20, y0 - 20, x0 + cols * cw + 20, y0 + rows * ch + 20, 20, rough=.4, seed=seed)
    for r in range(rows):
        for c in range(cols):
            idx = r * cols + c
            cx, cy = x0 + c * cw + cw / 2, y0 + r * ch
            b.rect(cx - cw * .4, cy + 6, cx + cw * .4, cy + 30, 225, rough=.3, seed=seed + idx, fg=True)
            if labels:
                b.text((cx, cy + 18), labels[idx], 16, 'Oswald', 'ink')
            b.ell(cx, cy + ch * .55, cw * .17, None, 0, 'tone', .3, seed + 300 + idx)
            b.stroke(circle(cx, cy + ch * .55, cw * .2), 2.4, seed + 400 + idx, 'fx', 160, closed=True, rough=.3)
            on = idx == lit and (not flicker or math.sin(t * 9) > -.6)
            b.ell(cx, cy + ch * .84, cw * .1, None, 255 if on else 70, 'tone', .3, seed + 500 + idx, fg=True)
            if on:
                b.ell(cx, cy + ch * .84, cw * .1, None, 255, 'acc', .3, seed + 500 + idx)
                b.glow(cx, cy + ch * .84, cw * .9, 200)


def elevator_dial(b, cx, cy, r, floor, seed=121, labels=('L', '1', '2', '3', '4', '5')):
    """art-deco floor indicator: half-dial with numbers and a needle. floor: float index into labels."""
    arc = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 40)]
    b.fill(arc + [(cx + r, cy + 20), (cx - r, cy + 20)], 230, seed=seed, fg=True)
    b.stroke(arc + [(cx + r, cy + 20), (cx - r, cy + 20), arc[0]], HERO * .8, seed + 1)
    n = len(labels)
    for i, lab in enumerate(labels):
        a = math.pi + (i + .5) / n * math.pi
        b.text((cx + r * .78 * math.cos(a), cy + r * .78 * math.sin(a)), lab, r * .16, 'Oswald', 'ink')
    a = math.pi + (floor + .5) / n * math.pi
    b.stroke([(cx, cy), (cx + r * .66 * math.cos(a), cy + r * .66 * math.sin(a))], SEC * 1.2, seed + 2, 'acc', taper=.3, rough=.2)
    b.stroke([(cx, cy), (cx + r * .66 * math.cos(a), cy + r * .66 * math.sin(a))], 2, seed + 3, rough=.2, taper=.5)
    b.ell(cx, cy, r * .07, None, 0, 'tone', .2)


def doors(b, x0, y0, x1, y1, open_u=0.0, seed=131, inside_tone=255, spill=True):
    """elevator doors sliding open from centre; light spills out as a soft wedge on the floor."""
    mid = (x0 + x1) / 2
    dw = (x1 - x0) / 2 * (1 - ease(open_u))      # visible width of each door leaf
    hw = (x1 - x0) / 2 - dw                       # half-width of the opening
    b.rect(x0, y0, x1, y1, inside_tone, rough=.3, seed=seed)
    for side in (-1, 1):
        a, c = (x0, x0 + dw) if side < 0 else (x1 - dw, x1)
        if c - a < 1:
            continue
        b.rect(a, y0, c, y1, 30, rough=.4, seed=seed + side)
        b.hatch([(a, y0), (c, y0), (c, y1), (a, y1)], 8, 90, HATCH, seed + 5 + side)
    b.stroke([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], HERO, seed + 9, taper=1)
    if spill and open_u > 0:
        g = int(220 * ease(open_u))
        b.soft([(mid - hw - 10, y1), (mid + hw + 10, y1), (mid + hw * 2.6 + 160, y1 + 900), (mid - hw * 2.6 - 160, y1 + 900)], g, 14)


def neon_sign(b, x, y, letters, h=110, t=0.0, dead=None, flick=None, seed=141, accent_letter=None):
    """vertical blade sign; one letter dead, one flickering."""
    n = len(letters)
    b.rect(x - h * .55, y - 30, x + h * .55, y + n * h + 30, 0, rough=.6, seed=seed)
    b.stroke([(x - h * .55, y - 30), (x + h * .55, y - 30), (x + h * .55, y + n * h + 30), (x - h * .55, y + n * h + 30), (x - h * .55, y - 30)], SEC, seed + 1, taper=1)
    for i, ch in enumerate(letters):
        cy = y + i * h + h / 2
        on = True
        if i == dead:
            on = False
        if i == flick:
            on = (math.sin(t * 23) + math.sin(t * 7.3)) > -.4
        if on:
            lay = 'acc' if i == accent_letter else 'fx'
            b.text((x, cy), ch, h * .78, 'Anton', lay, 255)
            b.glow(x, cy, h * 1.1, 170)
        else:
            b.text((x, cy), ch, h * .78, 'Anton', 'tone', 90)


def street_lamp(b, x, y, s=1.0, seed=151, t=0.0):
    b.stroke([(x, y), (x, y - 700 * s)], HERO * 1.4 * s, seed, taper=.9)
    b.stroke([(x, y - 700 * s), (x + 30 * s, y - 760 * s), (x + 110 * s, y - 770 * s)], HERO * s, seed + 1)
    head = [(x + 70 * s, y - 770 * s), (x + 150 * s, y - 770 * s), (x + 136 * s, y - 740 * s), (x + 84 * s, y - 740 * s)]
    b.fill(head, 0, seed=seed + 2)
    fl = .85 + .15 * math.sin(t * 17) * math.sin(t * 3.1)
    b.soft([(x + 84 * s, y - 740 * s), (x + 136 * s, y - 740 * s), (x + 330 * s, y + 20 * s), (x - 110 * s, y + 20 * s)], int(150 * fl), 20 * s)
    return (x + 110 * s, y - 740 * s)


def window_blinds(b, x0, y0, x1, y1, slats=10, t=0.0, seed=161, light_tone=255):
    """window seen from inside at night: bright gaps between dark slats, rain streaking outside."""
    b.rect(x0, y0, x1, y1, light_tone, rough=.3, seed=seed, fg=True)
    sh = (y1 - y0) / slats
    for i in range(slats):
        yy = y0 + i * sh
        b.rect(x0, yy + sh * .45, x1, yy + sh, 0, rough=.5, seed=seed + i)
    b.stroke([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], HERO, seed + 50, taper=1)
    b.stroke([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], SEC, seed + 51)


def corridor(b, cam, t=0.0, vp=(540, 760), seed=171, door_glow=1.0, end_label='409', accent_under=True, n_doors=4):
    """one-point-perspective hotel corridor. 4 depth layers: end wall (far), side walls (mid),
    doors + sconces (subject), foreground door frame edge (fg). cam: noir.Cam."""
    vx, vy = vp
    P = cam.P
    # far: end wall + door 409
    ew = [(vx - 120, vy - 170), (vx + 120, vy - 170), (vx + 120, vy + 150), (vx - 120, vy + 150)]
    b.fill(P(ew, .2), 40, seed=seed)
    dr = [(vx - 52, vy - 120), (vx + 52, vy - 120), (vx + 52, vy + 150), (vx - 52, vy + 150)]
    b.fill(P(dr, .2), 15, seed=seed + 1)
    b.stroke(P(dr + [dr[0]], .2), SEC, seed + 2, taper=1)
    tx, ty = P([(vx, vy - 70)], .2)[0]
    b.text((tx, ty), end_label, 26 * cam.k(.2), 'Oswald', 'fx', 210)
    if accent_under:  # light under the door: the accent
        ul = [(vx - 50, vy + 144), (vx + 50, vy + 144), (vx + 50, vy + 151), (vx - 50, vy + 151)]
        b.fill(P(ul, .2), 255, 'acc', .3, seed + 3)
        gx, gy = P([(vx, vy + 160)], .2)[0]
        b.soft(P([(vx - 60, vy + 150), (vx + 60, vy + 150), (vx + 160, vy + 260), (vx - 160, vy + 260)], .2), int(150 * door_glow), 10)
    # mid: walls/floor/ceiling (dark, halftoned), converging lines
    big = 2200
    for side in (-1, 1):
        wall = [(vx + side * 120, vy - 170), (vx + side * big, vy - big * 1.4), (vx + side * big, vy + big * 1.25), (vx + side * 120, vy + 150)]
        b.fill(P(wall, .5), 55, seed=seed + 10 + side, rough=0)
    floor = [(vx - 120, vy + 150), (vx + 120, vy + 150), (vx + big, vy + big * 1.25), (vx - big, vy + big * 1.25)]
    b.fill(P(floor, .5), 28, seed=seed + 14, rough=0)
    ceil = [(vx - 120, vy - 170), (vx + 120, vy - 170), (vx + big, vy - big * 1.4), (vx - big, vy - big * 1.4)]
    b.fill(P(ceil, .5), 8, seed=seed + 15, rough=0)
    # runner carpet with hatching
    run = [(vx - 40, vy + 150), (vx + 40, vy + 150), (vx + 700, vy + big * 1.25), (vx - 700, vy + big * 1.25)]
    b.fill(P(run, .5), 70, seed=seed + 16, rough=.4)
    for i in range(1, 14):
        f = (i / 14) ** 2.2
        yy = vy + 150 + f * (big * 1.25 - 150)
        hw = 40 + f * 660
        b.stroke(P([(vx - hw, yy), (vx + hw, yy)], .5), 1.2 + f * 6, seed + 30 + i, rough=.5)
    # subject: doors along both walls (depth-scaled), sconces with glow pools
    for i in range(n_doors):
        d = 1 - (i + 1) / (n_doors + 1)  # 0 near vp .. 1 near camera
        f = (1 - d) ** 0  # noqa
        k = 1 / (0.18 + d * 1.0)
        for side in (-1, 1):
            xn = vx + side * 120 * k
            xf_ = vx + side * 120 * (1 / (0.18 + (d + .07) * 1.0))
            top_n, bot_n = vy - 120 * k, vy + 150 * k
            top_f, bot_f = vy - 120 * (1 / (0.18 + (d + .07))), vy + 150 * (1 / (0.18 + (d + .07)))
            door = [(xn, top_n), (xf_, top_f), (xf_, bot_f), (xn, bot_n)]
            b.fill(P(door, 1.0), 10, seed=seed + 60 + i * 2 + side, rough=.6)
            b.stroke(P(door + [door[0]], 1.0), 1.5 + 4 / (d + .3), seed + 80 + i * 2 + side, taper=1)
            sx_, sy_ = P([(vx + side * 120 * k * 1.0, vy - 60 * k)], 1.0)[0]
            fl = .9 + .1 * math.sin(t * 11 + i * 2.1)
            b.glow(sx_ + side * 14 * k, sy_, 70 * k, int(140 * fl))
            b.ell(sx_ + side * 6 * k, sy_, 6 * k, 10 * k, 255, 'fx', .3, seed + 120 + i)
    # fg: near door-frame edge in pure black (1.4x parallax)
    fgp = [(-200, -200), (120, -200), (60, 2200), (-200, 2200)]
    b.fill(P(fgp, 1.4), 0, seed=seed + 200)


def facade(b, cam, t=0.0, seed=181, lit=((1, 2),), accent_win=None):
    """hotel exterior at night. far: sky + skyline (0.2). mid: facade grid of windows (0.5).
    subject: blade sign (1.0). fg: lamp post + wet street edge (1.4)."""
    P = cam.P
    b.rect(-400, -400, 1500, 2400, 25, rough=0)
    # far skyline
    rng = np.random.default_rng(seed)
    xs = -300
    while xs < 1400:
        w_ = rng.uniform(80, 180); h_ = rng.uniform(300, 700)
        b.fill(P([(xs, 1100 - h_), (xs + w_, 1100 - h_), (xs + w_, 1300), (xs, 1300)], .2), 70, seed=seed + int(xs), rough=.3)
        for k in range(int(rng.integers(1, 5))):
            wx, wy = xs + rng.uniform(10, w_ - 20), 1100 - h_ + rng.uniform(20, h_ - 40)
            b.fill(P([(wx, wy), (wx + 8, wy), (wx + 8, wy + 12), (wx, wy + 12)], .2), 255, 'fx', 0)
        xs += w_ + rng.uniform(-10, 20)
    # mid facade
    fx0, fx1 = 80, 1000
    b.fill(P([(fx0, 120), (fx1, 120), (fx1, 1900), (fx0, 1900)], .5), 0, seed=seed + 1)
    for r in range(8):
        for c in range(4):
            wx0, wy0 = fx0 + 60 + c * 220, 200 + r * 200
            win = [(wx0, wy0), (wx0 + 120, wy0), (wx0 + 120, wy0 + 140), (wx0, wy0 + 140)]
            on = (r, c) in lit
            b.fill(P(win, .5), 215 if on else 45, seed=seed + 10 + r * 9 + c, rough=.5)
            if on:
                b.glow(*P([(wx0 + 60, wy0 + 70)], .5)[0], 150, 140)
                if (r, c) == accent_win:
                    b.fill(P(win, .5), 255, 'acc', .5, seed + 300)
                # blinds in lit windows
                for k in range(5):
                    yy = wy0 + 14 + k * 26
                    b.fill(P([(wx0, yy), (wx0 + 120, yy), (wx0 + 120, yy + 9), (wx0, yy + 9)], .5), 0, seed=seed + 400 + k, rough=.3)
            b.stroke(P([(wx0 - 8, wy0 + 148), (wx0 + 128, wy0 + 148)], .5), SEC, seed + 500 + r * 9 + c)
        b.stroke(P([(fx0, 190 + r * 200), (fx1, 190 + r * 200)], .5), HATCH, seed + 600 + r, rough=.4)
    # brick hatching near the edge
    b.hatch(P([(fx0, 120), (fx0 + 50, 120), (fx0 + 50, 1900), (fx0, 1900)], .5), 9, 0, HATCH, seed + 700)


def stairs(b, cam, t=0.0, seed=191, steps=12, shadow=None):
    """stairwell going up-left into the dark, a wall to the right catching a cast shadow."""
    P = cam.P
    b.rect(-400, -400, 1500, 2400, 12, rough=0)
    wall = [(380, -200), (1300, -200), (1300, 2200), (380, 2200)]
    b.fill(P(wall, .5), 130, seed=seed, rough=0)
    for i in range(steps):
        y = 1820 - i * 120
        x = 120 + i * 40
        st = [(x - 300, y - 120), (x + 560, y - 120), (x + 560, y), (x - 300, y)]
        b.fill(P(st, 1.0), 20 if i % 2 else 35, seed=seed + 10 + i, rough=.5)
        b.stroke(P([(x - 300, y - 120), (x + 560, y - 120)], 1.0), SEC * (1.4 - i * .07), seed + 40 + i)
        b.fill(P([(x - 300, y - 120), (x + 560, y - 120), (x + 560, y - 104), (x - 300, y - 104)], 1.0), 210, 'tone', .4, seed + 60 + i)
    # banister (foreground, 1.4)
    rail = [(60, 2000), (980, 380)]
    b.stroke(P(rail, 1.4), HERO * 1.6, seed + 90, taper=.8)
    for k in range(8):
        u = k / 7
        x = lerp(60, 980, u); y = lerp(2000, 380, u)
        b.stroke(P([(x, y), (x, y + 260)], 1.4), SEC * 1.4, seed + 100 + k, taper=.7)
