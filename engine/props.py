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


# =========================================================================================== SIX CHAMBERS kit (2026-12-03)
# New characters + props for the "Six Chambers" series: fedora PI (Sam), femme fatale (Vera), press photo, banknotes,
# engraved lighter, revolver (side), revolver cylinder (front), bloodied cuff, chalk outline, evidence tent, orchid neon,
# coat rack, frosted office door. Same conventions as above (design units, neck base at (0,0), facing +x).
FEDORA = {
    'crown': [(-58, -170), (-52, -232), (-20, -252), (20, -244), (52, -254), (78, -232), (84, -172)],
    'band': [(-56, -176), (82, -178), (82, -192), (-56, -190)],
    'torso': [(-20, -4), (-120, 24), (-170, 80), (-190, 340), (180, 340), (168, 90), (118, 26), (30, -4)],
    'collar_back': [(-30, 0), (-78, -112), (-58, -122), (-6, -30)],
    'collar_front': [(28, -4), (70, -92), (88, -82), (62, 4)],
}
VERA = {
    'head': [(-36, -150), (-10, -182), (28, -186), (56, -170), (68, -148), (72, -128), (86, -110), (74, -102), (78, -94),
             (72, -88), (76, -80), (68, -66), (56, -54), (36, -46), (20, -26), (20, 0), (-16, 0), (-22, -40), (-44, -78), (-50, -118)],
    'hair': [(-56, -112), (-52, -170), (-18, -198), (30, -200), (64, -182), (76, -156), (50, -162), (10, -160), (-20, -140),
             (-30, -96), (-56, -62), (-80, -80), (-76, -118)],
    'hat': [(0, -196), (74, -208), (84, -186), (6, -176)],
    'veil': [(74, -208), (106, -150), (98, -100), (48, -112), (6, -176)],
    'lips': [(62, -85), (71, -88), (75, -82), (70, -77), (62, -79)],
    'torso': [(-14, -4), (-96, 20), (-136, 74), (-146, 340), (146, 340), (136, 80), (94, 22), (20, -4)],
}


def _brim(cx, cy, rx, ry, tilt=0.08):
    return rot([(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in np.linspace(0, 6.283, 40)], tilt, (cx, cy))


def fedora_hat(b, x, y, s=1.0, ang=0.0, flip=False, seed=301, L=(-1, -0.4), tone=0):
    """fedora alone (design units relative to the neck base of a fedora_bust); also used on hooks / the floor."""
    for i, P in enumerate((FEDORA['crown'], _brim(14, -172, 132, 20))):
        Q = _part(P, x, y, s, ang, (0, -10), flip)
        b.fill(Q, tone, seed=seed + i)
        b.rim(Q, L, 2.6 * s, seed + 5 + i)
    b.fill(_part(FEDORA['band'], x, y, s, ang, (0, -10), flip), 70, seed=seed + 3, rough=.4)


def fedora_bust(b, x, y, s=1.0, t=0.0, head_turn=0.0, L=(-1, -0.3), flip=False, seed=311, eye=0.0, breath=True,
                tone=0, cigarette=False):
    """Sam Calloway: fedora + trench with raised collar, face lost under the brim. eye>0 lights one eye
    (white glint + accent catchlight) - the 'it's me' beat."""
    by = y + (math.sin(t * 1.9) * 2.5 * s if breath else 0)
    neck = (0, -10)
    for i, nm in enumerate(('collar_back', 'torso')):
        P = _part(FEDORA[nm], x, by, s, flip=flip)
        b.fill(P, tone, seed=seed + i)
        b.rim(P, L, 3.2 * s, seed + 10 + i)
    head = _part(CLERK['head'], x, by, s, head_turn, neck, flip)
    b.fill(head, tone, seed=seed + 3)
    b.rim(head, L, 3.0 * s, seed + 13)
    cf = _part(FEDORA['collar_front'], x, by, s, flip=flip)
    b.fill(cf, tone, seed=seed + 4)
    b.rim(cf, L, 2.6 * s, seed + 14)
    fedora_hat(b, x, by, s, head_turn, flip, seed + 20, L, tone)
    b.stroke(_part([(-14, 20), (-50, 150), (-36, 300)], x, by, s, flip=flip), SEC * s, seed + 30, 'fx', 70)  # lapel edge
    if eye > 0:
        ex, ey = _part([(60, -128)], x, by, s, head_turn, neck, flip)[0]
        b.ell(ex, ey, 9 * s, 4.5 * s, int(255 * eye), 'fx', .2, seed + 40)
        b.ell(ex + (2 if not flip else -2) * s, ey, 3.2 * s, 3.2 * s, 255, 'acc', .1, seed + 41)
        b.glow(ex, ey, 18 * s, int(90 * eye))
    if cigarette:
        mx, my = _part([(84, -66)], x, by, s, head_turn, neck, flip)[0]
        d = -1 if flip else 1
        b.stroke([(mx, my), (mx + d * 46 * s, my + 8 * s)], 5 * s, seed + 50, 'fx', 230, taper=.9, rough=.2)
        b.ell(mx + d * 48 * s, my + 8 * s, 4 * s, 4 * s, 255, 'fx', .2, seed + 51)
        b.glow(mx + d * 48 * s, my + 8 * s, 30 * s, 170)
        sm = [(mx + d * (48 + 10 * k) * s + math.sin(t * 1.3 + k) * 14 * s, my - (20 + 70 * k) * s) for k in range(6)]
        b.soft([(px - 26 * s, py) for px, py in sm] + [(px + 26 * s, py) for px, py in sm[::-1]], 70, 14 * s)
    return head


def vera_bust(b, x, y, s=1.0, t=0.0, head_turn=0.0, L=(1, -0.3), flip=False, seed=331, lips=True, veil=True, tone=0):
    """Vera Voss: finger-wave bob, tilted pillbox hat with a net veil, fur collar; lips are the accent."""
    by = y + math.sin(t * 1.6) * 2 * s
    neck = (0, -10)
    T = _part(VERA['torso'], x, by, s, flip=flip)
    b.fill(T, tone, seed=seed)
    b.rim(T, L, 3 * s, seed + 1)
    for k in range(9):  # fur collar: a ring of soft bumps
        u = k / 8
        cx, cy = _part([(-112 + 224 * u, 14 - 22 * math.sin(u * math.pi))], x, by, s, flip=flip)[0]
        b.ell(cx, cy, 30 * s, 22 * s, tone, 'tone', 1.4, seed + 10 + k)
    b.rim(_part([(-130, 30), (-60, -12), (0, -20), (60, -12), (130, 30)], x, by, s, flip=flip), L, 2.4 * s, seed + 20)
    for i, nm in enumerate(('hair', 'head', 'hat')):
        P = _part(VERA[nm], x, by, s, head_turn, neck, flip)
        b.fill(P, tone, seed=seed + 30 + i)
        b.rim(P, L, 2.8 * s, seed + 40 + i)
    if veil:
        V = _part(VERA['veil'], x, by, s, head_turn, neck, flip)
        b.hatch(V, 6 * s, 35, 1.1 * s, seed + 50, cross=True, layer='fx', jitter=.3)
    if lips:
        b.fill(_part(VERA['lips'], x, by, s, head_turn, neck, flip), 255, 'acc', .2, seed + 60)
    ex, ey = _part([(-8, -66)], x, by, s, head_turn, neck, flip)[0]  # pearl earring
    b.ell(ex, ey, 5 * s, 6 * s, 255, 'fx', .2, seed + 61)


def _guest_polys(sway=0.0, t=0.0):
    sw = math.sin(t * 1.3) * 4 * sway
    coat = [(px + (sw if py > 100 else 0), py) for px, py in GUEST['coat']]
    bx, byy, rx, ry = GUEST['brim']
    brim = [(bx + rx * math.cos(a), byy + ry * math.sin(a)) for a in np.linspace(0, 6.283, 40)]
    return [GUEST['legs'], coat, GUEST['collar'], GUEST['head'], GUEST['crown'], brim]


def figure(b, x, y, s=1.0, ang=0.0, t=0.0, sway=0.0, tone=0, L=None, seed=341, step=0.0):
    """the hat-and-coat man at any rotation (stands at feet=(x,y) when ang=0). step: 0..1 walk stride."""
    polys = _guest_polys(sway, t)
    if step:
        a = math.sin(step * math.pi * 2) * 40
        polys[0] = [(px + (a if px > 0 else -a) * clamp((py - 250) / 170), py) for px, py in GUEST['legs']]
    for i, P in enumerate(polys):
        Q = xf([(px, py - 420) for px, py in P], x, y, s, ang)
        b.fill(Q, tone, seed=seed + i)
        if L:
            b.rim(Q, L, 2.6 * s, seed + 10 + i)


def photograph(b, cx, cy, w, h, ang=0.0, t=0.0, seed=351, caption='BLUE ORCHID  2:04 A.M.', step=.35, rain=True):
    """press photo (white border, caption strip): a lit back door at night and the hat-and-coat man stepping out."""
    def M(P):
        return xf([(px - w / 2, py - h / 2) for px, py in P], cx, cy, 1.0, ang)
    b.fill(M([(10, 14), (w + 14, 18), (w + 12, h + 16), (8, h + 12)]), 0, seed=seed)          # drop shadow
    b.fill(M([(0, 0), (w, 0), (w, h), (0, h)]), 238, seed=seed + 1, rough=.4, fg=True)       # paper print
    m, mb = w * .06, h * .13
    iw, ih = w - 2 * m, h - m - mb
    b.fill(M([(m, m), (m + iw, m), (m + iw, m + ih), (m, m + ih)]), 28, seed=seed + 2, rough=.2)
    d0, d1 = m + iw * .5, m + iw * .86
    dt_, db = m + ih * .12, m + ih * .96
    b.fill(M([(d0, dt_), (d1, dt_), (d1, db), (d0, db)]), 225, seed=seed + 3, rough=.3, fg=True)   # lit doorway
    b.stroke(M([(d0 - 6, db), (d0 - 6, dt_ - 6), (d1 + 6, dt_ - 6), (d1 + 6, db)]), SEC * w / 900, seed + 4)
    b.fill(M([(m, db), (m + iw, db), (m + iw, m + ih), (m, m + ih)]), 14, seed=seed + 5, rough=.2)  # wet ground
    b.fill(M([(d0, db), (d1, db), (d1 + iw * .2, m + ih), (d0 - iw * .25, m + ih)]), 150, seed=seed + 6, rough=.3)
    fs = ih * .78 / 834
    fx_, fy_ = M([((d0 + d1) / 2 - iw * .04, db + ih * .015)])[0]
    figure(b, fx_, fy_, fs, ang, t, 0, 0, None, seed + 10, step)
    if rain:
        rng = np.random.default_rng(seed)
        for k in range(26):
            px, py = rng.uniform(m, m + iw), rng.uniform(m, m + ih - 30)
            b.stroke(M([(px, py), (px - 6, py + 34)]), 1.3 * w / 900, seed + 40 + k, 'fx', 170, rough=0)
    b.text(M([(w / 2, h - mb / 2)])[0], caption, mb * .34, 'Caveat', 'ink', 255, 'mm', -math.degrees(ang))
    b.stroke(M([(0, 0), (w, 0), (w, h), (0, h), (0, 0)]), 2.2 * w / 700, seed + 7, rough=.5, taper=1)


def banknotes(b, x, y, s=1.0, n=5, spread=.16, ang=0.0, seed=361):
    """a fan of $100 bills (pivot = bottom-left corner)."""
    for i in range(n):
        a = ang + (i - (n - 1) / 2) * spread
        P = [(0, -130), (300, -130), (300, 0), (0, 0)]
        Q = xf(P, x, y, s, a)
        b.fill(xf([(8, -122), (308, -122), (308, 8), (8, 8)], x, y, s, a), 0, seed=seed + 40 + i)
        b.fill(Q, 205, seed=seed + i, rough=.4, fg=True)
        b.stroke(xf([(14, -116), (286, -116), (286, -14), (14, -14), (14, -116)], x, y, s, a), 1.6 * s, seed + 10 + i, rough=.4, taper=1)
        ox, oy = xf([(150, -65)], x, y, s, a)[0]
        b.ell(ox, oy, 34 * s, 40 * s, 110, 'tone', .4, seed + 20 + i, fg=True)
        b.stroke(circle(ox, oy, 34 * s, 40 * s), 1.6 * s, seed + 30 + i, closed=True, rough=.3)
        for cx_, cy_ in ((40, -98), (262, -30)):
            px, py = xf([(cx_, cy_)], x, y, s, a)[0]
            b.text((px, py), '100', 20 * s, 'Oswald', 'ink', 255, 'mm', -math.degrees(a))


def lighter(b, x, y, s=1.0, ang=0.0, glint=1.0, engraving='S.C.', seed=371, open_u=0.0):
    """engraved flip-top lighter: brushed chrome as mid-tone dots, the engraving catches the lamp."""
    body = [(-36, -46), (36, -46), (40, -40), (40, 58), (34, 64), (-34, 64), (-40, 58), (-40, -40)]
    lid = [(-38, -50), (38, -50), (40, -96), (34, -102), (-34, -102), (-40, -96)]
    b.fill(xf([(px + 8, py + 10) for px, py in body], x, y, s, ang), 0, seed=seed)
    b.fill(xf(body, x, y, s, ang), 170, seed=seed + 1, rough=.3, fg=True)
    b.fill(xf([(-40, -40), (-12, -40), (-12, 64), (-34, 64), (-40, 58)], x, y, s, ang), 95, seed=seed + 2, rough=.3, fg=True)
    L = xf(lid, x, y, s, ang - open_u * 1.4)
    b.fill(L, 150, seed=seed + 3, rough=.3, fg=True)
    b.stroke(xf(body + [body[0]], x, y, s, ang), 3 * s, seed + 4, taper=1, rough=.4)
    b.stroke(L + [L[0]], 3 * s, seed + 5, taper=1, rough=.4)
    hx, hy = xf([(26, 8)], x, y, s, ang)[0]
    b.stroke([xf([(24, -38)], x, y, s, ang)[0], xf([(24, 56)], x, y, s, ang)[0]], 5 * s, seed + 6, 'fx', int(255 * glint), taper=.3, rough=0)
    ex, ey = xf([(6, 14)], x, y, s, ang)[0]
    b.text((ex + 1.5 * s, ey + 1.5 * s), engraving, 30 * s, 'Caveat', 'fx', int(200 * glint), 'mm', -math.degrees(ang))
    b.text((ex, ey), engraving, 30 * s, 'Caveat', 'ink', 255, 'mm', -math.degrees(ang))
    if glint > .5:
        gx, gy = xf([(24, -30)], x, y, s, ang)[0]
        b.glow(gx, gy, 60 * s, int(200 * glint))


def revolver(b, x, y, s=1.0, ang=0.0, seed=381, L=(-1, -0.6), tone=0):
    """.38 revolver, side view, muzzle to +x."""
    parts = [[(40, -26), (300, -26), (300, -4), (40, -4)],                       # barrel
             [(282, -26), (290, -40), (298, -26)],                               # front sight
             [(60, -4), (232, -4), (232, 7), (60, 7)],                           # ejector rod
             [(-62, -42), (52, -42), (58, 10), (12, 32), (-42, 36), (-70, 0)],     # frame
             [(-60, -36), (-98, -68), (-86, -78), (-46, -46)],                     # hammer
             [(-50, 24), (-18, 30), (-58, 172), (-130, 178), (-120, 150), (-82, 40)]]  # grip
    for i, P in enumerate(parts):
        Q = xf(P, x, y, s, ang)
        b.fill(Q, tone, seed=seed + i)
        b.rim(Q, L, 2.6 * s, seed + 10 + i, .3)
    cyl = xf([(-30, -40), (46, -40), (46, 22), (-30, 22)], x, y, s, ang)
    b.fill(cyl, 26, seed=seed + 20)
    for k in range(3):
        fx0 = -18 + k * 24
        b.stroke(xf([(fx0, -34), (fx0, 16)], x, y, s, ang), 3 * s, seed + 21 + k, 'fx', 110, taper=.4)
    b.stroke(xf([(-6, 30), (2, 66), (-40, 72), (-58, 42)], x, y, s, ang), 5 * s, seed + 30, taper=.8)        # guard
    b.stroke(xf([(-14, 30), (-22, 52)], x, y, s, ang), 5 * s, seed + 31, taper=.5)                          # trigger
    b.hatch(xf([(-56, 50), (-30, 46), (-64, 160), (-116, 164)], x, y, s, ang), 7 * s, 45, 1.2 * s, seed + 32, True, 'fx')
    b.stroke(xf([(44, -22), (296, -22)], x, y, s, ang), 2.4 * s, seed + 33, 'fx', 200, taper=.3, rough=.2)  # barrel shine


def cylinder(b, cx, cy, r, rot_=0.0, empty=(0,), seed=391, glow_empty=1.0, L=(-1, -1)):
    """revolver cylinder, front view: six chambers; `empty` chamber indices are black holes ringed in the accent.
    rot_ in radians (chamber 0 points up at rot_=0)."""
    b.ell(cx + r * .06, cy + r * .08, r * 1.02, None, 0, 'tone', .4, seed)
    b.ell(cx, cy, r, None, 30, 'tone', .4, seed + 1)
    lit = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(math.pi * .75, math.pi * 1.75, 24)] + [(cx, cy)]
    b.hatch(lit, r * .06, 45, 1.3, seed + 2, False, 'fx', .3)
    for k in range(6):  # flutes between chambers
        a = rot_ - math.pi / 2 + (k + .5) * math.pi / 3
        fa, fb = cx + r * .86 * math.cos(a), cy + r * .86 * math.sin(a)
        b.fill(rot(circle(fa, fb, r * .16, r * .09, 20), a, (fa, fb)), 8, 'tone', .3, seed + 10 + k)
    for k in range(6):
        a = rot_ - math.pi / 2 + k * math.pi / 3
        hx, hy = cx + r * .56 * math.cos(a), cy + r * .56 * math.sin(a)
        if k in empty:
            b.ell(hx, hy, r * .19, None, 0, 'tone', .2, seed + 20 + k)
            b.stroke(circle(hx, hy, r * .2, r * .2, 32), max(3, r * .035), seed + 30 + k, 'acc', closed=True, rough=.2)
            if glow_empty:
                b.glow(hx, hy, r * .5, int(110 * glow_empty))
        else:
            b.ell(hx, hy, r * .19, None, 205, 'tone', .2, seed + 20 + k, fg=True)
            b.ell(hx, hy, r * .13, None, 150, 'tone', .2, seed + 40 + k, fg=True)
            b.ell(hx, hy, r * .055, None, 235, 'tone', .2, seed + 50 + k, fg=True)
            b.stroke(circle(hx, hy, r * .19, r * .19, 32), max(2, r * .02), seed + 60 + k, closed=True, rough=.3)
            b.ell(hx - r * .06, hy - r * .06, r * .04, r * .025, 255, 'fx', .1, seed + 70 + k)
    b.ell(cx, cy, r * .1, None, 190, 'tone', .2, seed + 80, fg=True)
    b.stroke(circle(cx, cy, r * .1, r * .1, 24), 2.5, seed + 81, closed=True, rough=.2)
    b.rim(circle(cx, cy, r, r, 64), L, max(3, r * .02), seed + 82, .2)


def bloody_cuff(b, x, y, s=1.0, ang=0.0, stain=1.0, seed=401, L=(-1, -0.5)):
    """coat sleeve + white shirt cuff with a blood stain (accent) and a cufflink; the hand comes out above."""
    sl = xf([(-90, -40), (70, -64), (110, 260), (-130, 280)], x, y, s, ang)
    b.fill(sl, 0, seed=seed)
    b.rim(sl, L, 3 * s, seed + 1)
    cf = xf([(-78, -46), (66, -66), (74, -6), (-70, 14)], x, y, s, ang)
    b.fill(cf, 236, seed=seed + 2, rough=.4, fg=True)
    b.stroke(cf + [cf[0]], 2.6 * s, seed + 3, taper=1)
    lx, ly = xf([(44, -34)], x, y, s, ang)[0]
    b.ell(lx, ly, 9 * s, 7 * s, 120, 'tone', .3, seed + 4, fg=True)
    b.stroke(circle(lx, ly, 9 * s, 7 * s, 20), 2 * s, seed + 5, closed=True)
    if stain > 0:
        rng = np.random.default_rng(seed)
        c = xf([(-20, -24)], x, y, s, ang)[0]
        rr = 30 * s * stain
        blob = [(c[0] + rr * (1 + .35 * rng.uniform(-1, 1)) * math.cos(a), c[1] + rr * .7 * (1 + .35 * rng.uniform(-1, 1)) * math.sin(a))
                for a in np.linspace(0, 6.283, 16)]
        b.fill(blob, 255, 'acc', 1.0, seed + 6)
        b.spatter(c[0] + 40 * s, c[1] - 10 * s, int(7 * stain), 26 * s, seed + 7, 'acc', 3 * s)
    hand(b, *xf([(-4, -90)], x, y, s, ang)[0], s * .9, ang + .1, 0, L, seed + 10, grip=False)


def chalk_outline(b, x, y, s=1.0, ang=0.0, seed=411, val=230):
    """a sprawled body outline in white chalk on a dark floor (head at -y)."""
    strokes = [
        circle(0, -230, 38, 44, 28),
        [(-24, -190), (-60, -170), (-150, -230), (-176, -210), (-90, -140), (-62, -60), (-70, 60), (-120, 230), (-96, 244), (-30, 80)],
        [(24, -190), (64, -168), (120, -96), (170, -40), (150, -20), (96, -80), (66, -60), (70, 60), (40, 250), (14, 246), (0, 90), (-30, 80)],
    ]
    for i, P in enumerate(strokes):
        b.stroke(xf(P, x, y, s, ang), 5 * s, seed + i, 'fx', val, taper=.7, closed=(i == 0), rough=1.3)


def evidence_tent(b, x, y, s=1.0, num='1', seed=421):
    P = [(-40, 0), (40, 0), (30, -70), (-30, -70)]
    b.fill(xf([(px + 10, py + 6) for px, py in P], x, y, s), 0, seed=seed)
    b.fill(xf(P, x, y, s), 230, seed=seed + 1, rough=.3, fg=True)
    b.stroke(xf(P + [P[0]], x, y, s), 2.4 * s, seed + 2, taper=1)
    b.text((x, y - 34 * s), num, 40 * s, 'Oswald', 'ink')


def orchid_neon(b, x, y, s=1.0, t=0.0, seed=431, words='BLUE ORCHID', flick=True):
    """club sign: an orchid drawn in accent neon tube + the name in white neon, with a dying flicker."""
    on = 1.0 if not flick else (1.0 if (math.sin(t * 19) + math.sin(t * 7.7)) > -1.1 else .25)
    b.rect(x - 250 * s, y - 230 * s, x + 250 * s, y + 120 * s, 8, rough=.5, seed=seed)
    b.stroke([(x - 250 * s, y - 230 * s), (x + 250 * s, y - 230 * s), (x + 250 * s, y + 120 * s), (x - 250 * s, y + 120 * s), (x - 250 * s, y - 230 * s)], SEC * s, seed + 1, taper=1)
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        px, py = x + 62 * s * math.cos(a), y - 110 * s + 62 * s * math.sin(a)
        petal = circle(px, py, 34 * s, 22 * s, 24)
        petal = rot(petal, a, (px, py))
        b.stroke(petal, 4.5 * s, seed + 10 + k, 'acc', closed=True, rough=.2)
    b.ell(x, y - 110 * s, 12 * s, None, 255, 'acc', .2, seed + 20)
    b.glow(x, y - 110 * s, 220 * s, int(150 * on))
    b.text((x, y + 40 * s), words, 62 * s, 'Anton', 'fx', int(255 * on))
    b.glow(x, y + 40 * s, 300 * s, int(120 * on))


def coat_rack(b, x, y, s=1.0, seed=441, L=(-1, -0.3), coat=True, hat=True):
    """bentwood coat stand with Sam's trench + fedora: the same silhouette as the photo."""
    b.stroke([(x, y), (x, y - 1100 * s)], HERO * 1.1 * s, seed, taper=.9)
    for d in (-1, 1):
        b.stroke([(x, y), (x + d * 110 * s, y + 30 * s)], SEC * 1.4 * s, seed + 1 + d, taper=.6)
        b.stroke([(x, y - 1060 * s), (x + d * 70 * s, y - 1110 * s), (x + d * 90 * s, y - 1080 * s)], SEC * 1.2 * s, seed + 3 + d)
    if coat:
        C = xf([(-26, 0), (-104, 60), (-124, 360), (-96, 640), (96, 640), (124, 360), (104, 60), (26, 0)], x, y - 1060 * s, s)
        b.fill(C, 0, seed=seed + 10)
        b.rim(C, L, 3 * s, seed + 11)
        b.stroke(xf([(-120, 330), (120, 320)], x, y - 1060 * s, s), 3 * s, seed + 12, 'fx', 120, rough=.6)   # belt
        b.stroke(xf([(0, 10), (-30, 250), (-10, 620)], x, y - 1060 * s, s), 2.4 * s, seed + 13, 'fx', 90)
    if hat:
        fedora_hat(b, x - 6 * s, y - 885 * s, s * 1.05, .12, False, seed + 20, L)


def frosted_door(b, x0, y0, x1, y1, t=0.0, lines=('SAM CALLOWAY', 'PRIVATE INVESTIGATIONS'), shadow=None, seed=451):
    """office door with a frosted glass pane; `shadow` = (u 0..1, scale) draws Vera's silhouette walking away
    behind the glass (u=0 close and big, u=1 gone)."""
    b.rect(x0, y0, x1, y1, 26, rough=.4, seed=seed)
    gx0, gy0, gx1, gy1 = x0 + (x1 - x0) * .1, y0 + (y1 - y0) * .06, x1 - (x1 - x0) * .1, y0 + (y1 - y0) * .5
    b.rect(gx0, gy0, gx1, gy1, 178, rough=.3, seed=seed + 1, fg=True)
    b.soft([(gx0, gy0), (gx1, gy0), (gx1, gy1), (gx0, gy1)], 110, 30)
    if shadow:
        u, sc = shadow
        if u < 1:
            k = sc * (1 - .55 * u)
            vera_bust(b, (gx0 + gx1) / 2 + 40 * u, gy1 + 30 - 60 * u, k, t, 0, (1, 0), True, seed + 9, lips=False, veil=False, tone=int(70 + 110 * u))
    b.stroke([(gx0, gy0), (gx1, gy0), (gx1, gy1), (gx0, gy1), (gx0, gy0)], SEC, seed + 2, taper=1)
    cx = (gx0 + gx1) / 2
    b.text((cx, gy0 + (gy1 - gy0) * .3), lines[0], (gx1 - gx0) * .1, 'Oswald', 'ink')
    b.text((cx, gy0 + (gy1 - gy0) * .44), lines[1], (gx1 - gx0) * .055, 'Oswald', 'ink')
    for k in range(4):  # lower panels
        yy = gy1 + 40 + k * (y1 - gy1 - 60) / 4
        b.stroke([(gx0, yy), (gx1, yy)], HATCH * 1.4, seed + 10 + k, 'fx', 70)
    b.ell(x1 - (x1 - x0) * .12, (gy1 + y1) / 2, 14, None, 160, 'tone', .3, seed + 20, fg=True)


# =========================================================================================== SIX CHAMBERS P2 kit (2026-12-03)
# The Blue Orchid: Lou the singer, stage mic, bartender, alley camera, Det. Ruiz, brick wall, bullet hole, slug, holder.
LOU = {
    'hair': [(-62, -104), (-58, -176), (-22, -206), (34, -208), (76, -188), (96, -152), (92, -118), (72, -110), (60, -138),
             (32, -156), (0, -150), (-22, -120), (-38, -70), (-58, -16), (-98, 2), (-108, -40), (-88, -80)],
    'lips': [(64, -84), (73, -87), (77, -81), (72, -76), (64, -78)],
    'torso': [(-12, -4), (-80, 26), (-122, 74), (-138, 340), (138, 340), (126, 80), (84, 26), (18, -4)],
    'gown': [(-128, 120), (-60, 96), (0, 120), (60, 96), (128, 120), (138, 340), (-138, 340)],
}
RUIZ = {
    'crown': [(-60, -178), (-54, -226), (-14, -246), (34, -244), (70, -226), (80, -178)],
    'brim': [(-130, -150), (-110, -176), (-40, -188), (60, -188), (130, -176), (156, -142), (120, -152), (20, -162), (-80, -160), (-120, -140)],
    'cape': [(-24, -6), (-130, 30), (-220, 160), (-236, 340), (236, 340), (214, 150), (126, 28), (34, -6)],
    'collar': [(-34, 6), (-70, -60), (-40, -70), (0, -16), (40, -70), (74, -60), (40, 6)],
}


def cig_holder(b, x, y, s=1.0, ang=-.5, t=0.0, ember=1.0, seed=461, smoke=True):
    """long cigarette holder (pivot = mouthpiece end), lit tip at the far end with a curl of smoke."""
    tip = xf([(260, 0)], x, y, s, ang)[0]
    b.fill(xf([(-4, -5), (202, -6), (202, 6), (-4, 5)], x, y, s, ang), 0, seed=seed, rough=.2)                  # black lacquer stem
    b.fill(xf([(196, -9), (206, -9), (206, 9), (196, 9)], x, y, s, ang), 170, seed=seed + 4, rough=.1, fg=True)    # silver collar
    b.fill(xf([(206, -6), (258, -6), (260, 6), (206, 6)], x, y, s, ang), 235, seed=seed + 2, rough=.1, fg=True)    # cigarette
    b.stroke(xf([(10, -3), (190, -3)], x, y, s, ang), 1.6 * s, seed + 1, 'fx', 170, taper=.4, rough=0)
    if ember:
        b.ell(tip[0], tip[1], 5 * s, 5 * s, 255, 'acc', .2, seed + 3)
        b.glow(tip[0], tip[1], 34 * s, int(170 * ember))
    if smoke:
        sm = [(tip[0] + math.sin(t * 1.2 + k * .9) * 18 * s, tip[1] - (12 + 60 * k) * s) for k in range(7)]
        b.soft([(px - 22 * s, py) for px, py in sm] + [(px + 22 * s, py) for px, py in sm[::-1]], 70, 14 * s)


def lou_bust(b, x, y, s=1.0, t=0.0, head_turn=0.0, L=(-1, -0.3), flip=False, seed=471, sing=0.0, holder=False,
             orchid=True, tone=0, hand_up=1.0) -> None:
    """Lou "the Canary": peekaboo wave over one eye, off-shoulder sequin gown that twinkles, an orchid in her
    hair, red lips (accent) that part when she sings, long gloved hand holding a cigarette holder."""
    by = y + math.sin(t * 1.7) * 2 * s
    neck = (0, -10)
    T = _part(LOU['torso'], x, by, s, flip=flip)
    b.fill(T, tone, seed=seed)
    b.rim(T, L, 3 * s, seed + 1)
    G = _part(LOU['gown'], x, by, s, flip=flip)
    b.fill(G, 14, seed=seed + 2, rough=.4)
    b.stroke(_part([(-128, 120), (-60, 96), (0, 120), (60, 96), (128, 120)], x, by, s, flip=flip), 2.2 * s, seed + 3, 'fx', 200)
    rng = np.random.default_rng(seed)
    for k in range(70):                      # sequins: each one winks on its own beat
        px, py = rng.uniform(-125, 125), rng.uniform(130, 330)
        on = .5 + .5 * math.sin(t * rng.uniform(3, 7) + rng.uniform(0, 6.3))
        if on > .55:
            qx, qy = _part([(px, py)], x, by, s, flip=flip)[0]
            b.ell(qx, qy, 2.6 * s, 2.6 * s, int(255 * on), 'fx', .1, seed + 10 + k)
            if on > .93:
                b.glow(qx, qy, 16 * s, 150)
    head = _part(VERA['head'], x, by, s, head_turn, neck, flip)
    b.fill(head, tone, seed=seed + 90)
    b.rim(head, L, 2.8 * s, seed + 91)
    H = _part(LOU['hair'], x, by, s, head_turn, neck, flip)
    b.fill(H, tone, seed=seed + 92)
    b.rim(H, L, 2.8 * s, seed + 93)
    for k in range(3):                        # finger-wave highlights
        b.stroke(_part([(-50 + 10 * k, -120 - 20 * k), (-10 + 12 * k, -150 - 14 * k), (40 + 6 * k, -170 - 6 * k)], x, by, s, head_turn, neck, flip),
                 2 * s, seed + 94 + k, 'fx', 110, rough=.3)
    if orchid:
        ox, oy = _part([(-34, -178)], x, by, s, head_turn, neck, flip)[0]
        for k in range(5):
            a = k * 2 * math.pi / 5 + .3
            b.fill(rot(circle(ox + 13 * s * math.cos(a), oy + 13 * s * math.sin(a), 11 * s, 7 * s, 16), a,
                       (ox + 13 * s * math.cos(a), oy + 13 * s * math.sin(a))), 255, 'acc', .2, seed + 100 + k)
        b.ell(ox, oy, 4 * s, 4 * s, 255, 'fx', .1, seed + 106)
    b.fill(_part(LOU['lips'], x, by, s, head_turn, neck, flip), 255, 'acc', .2, seed + 110)
    if sing > 0:
        mx, my = _part([(71, -81.5)], x, by, s, head_turn, neck, flip)[0]
        b.ell(mx, my, 3.2 * s, 2.4 * s * sing, 0, 'tone', .1, seed + 111)
    if holder and hand_up > 0:
        hx, hy = _part([(118, 40 - 30 * hand_up)], x, by, s, flip=flip)[0]
        b.fill(_part([(40, 330), (96, 330), (134, 60 - 30 * hand_up), (100, 40 - 30 * hand_up)], x, by, s, flip=flip), 0, seed=seed + 120)  # gloved forearm
        hand(b, hx, hy, s * .55, (-.4 if not flip else .4) - 1.2, 0, L, seed + 121, grip=True)
        d = -1 if flip else 1
        cig_holder(b, hx + d * 10 * s, hy - 30 * s, s * .9, -.9 if not flip else math.pi + .9, t, 1.0, seed + 130)
    return head


def stage_mic(b, x, y, s=1.0, ang=0.0, seed=481, L=(-1, -0.4), floor_y=None):
    """1940s ribbon mic on a chrome stand: (x, y) = centre of the grille head."""
    if floor_y is not None:
        b.stroke([(x, y + 70 * s), (x, floor_y)], 9 * s, seed, 'tone', 30, taper=1, rough=.2)
        b.stroke([(x - 3 * s, y + 70 * s), (x - 3 * s, floor_y)], 2 * s, seed + 1, 'fx', 170, taper=.6, rough=.1)
        b.ell(x, floor_y, 70 * s, 12 * s, 20, 'tone', .3, seed + 2)
    yoke = xf([(-48, 10), (-52, 70), (52, 70), (48, 10)], x, y, s, ang)
    b.stroke(yoke, 6 * s, seed + 3, 'tone', 20, taper=1, rough=.2)
    head = xf([(px * 46, py * 70) for px, py in [(math.cos(a), math.sin(a)) for a in np.linspace(0, 6.283, 40)]], x, y, s, ang)
    b.fill(head, 40, seed=seed + 4, rough=.2)
    b.rim(head, L, 3 * s, seed + 5, .2)
    for k in range(-5, 6):                    # grille slats
        hw = 40 * math.sqrt(max(0, 1 - (k / 6) ** 2))
        b.stroke(xf([(-hw, k * 11), (hw, k * 11)], x, y, s, ang), 1.6 * s, seed + 10 + k, 'fx', 120, rough=0)
    b.stroke(xf([(-30, -50), (-38, 20)], x, y, s, ang), 4 * s, seed + 30, 'fx', 230, taper=.3, rough=0)   # chrome shine


def bartender_bust(b, x, y, s=1.0, t=0.0, lean=0.0, L=(-1, -0.3), flip=False, seed=491, tone=0, towel=True):
    """the Orchid's barman: slicked hair, thin moustache, white shirt + black vest + bow tie, towel on the shoulder.
    lean rotates the whole bust forward (toward +x) around the waist."""
    by = y + math.sin(t * 1.5) * 2 * s
    ang = lean
    def Pt(P, turn=0.0):
        return _part(P, x, by, s, ang + turn, (0, 340), flip)
    T = Pt(CLERK['torso'])
    b.fill(T, tone, seed=seed)
    b.rim(T, L, 3.2 * s, seed + 1)
    shirt = Pt([(-14, -2), (24, -2), (40, 150), (6, 230), (-30, 150)])
    b.fill(shirt, 222, seed=seed + 2, rough=.3, fg=True)
    b.stroke(Pt([(-14, -2), (-30, 150), (6, 230), (40, 150), (24, -2)]), SEC * s, seed + 3)
    for k in range(3):
        bx_, by_ = Pt([(6, 60 + 50 * k)])[0]
        b.ell(bx_, by_, 4 * s, 4 * s, 0, 'tone', .1, seed + 4 + k)
    bow = Pt([(-22, 0), (4, 12), (30, 0), (30, 26), (4, 16), (-22, 26)])
    b.fill(bow, 0, seed=seed + 8)
    head = Pt(CLERK['head'])
    b.fill(head, tone, seed=seed + 9)
    b.rim(head, L, 3.2 * s, seed + 10)
    hair = Pt([(-54, -138), (-48, -186), (-10, -208), (40, -208), (74, -192), (86, -166), (50, -180), (0, -178), (-30, -160), (-44, -134)])
    b.fill(hair, tone, seed=seed + 11)
    for k in range(4):
        b.stroke(Pt([(-40 + 6 * k, -150 - 12 * k), (10, -186 - 4 * k + 6), (60, -190 + 4 * k)]), 1.8 * s, seed + 12 + k, 'fx', 150, rough=.2)
    b.stroke(Pt([(70, -76), (90, -80), (98, -74)]), 4 * s, seed + 20, 'fx', 120, rough=.2)   # moustache catching light
    ex, ey = Pt([(64, -124)])[0]
    b.ell(ex, ey, 5 * s, 2.4 * s, 230, 'fx', .1, seed + 21)
    if towel:
        tw = Pt([(-100, 20), (-40, 6), (-34, 40), (-70, 220), (-118, 200), (-120, 60)])
        b.fill(tw, 200, seed=seed + 22, rough=.6, fg=True)
        b.stroke(tw + [tw[0]], 2.4 * s, seed + 23, taper=1)
        b.hatch(tw, 9 * s, 80, 1.1 * s, seed + 24, layer='ink', jitter=.5)
    return head


def sec_camera(b, x, y, s=1.0, ang=-.35, t=0.0, rec=1.0, new=1.0, seed=501, L=(-1, -0.5)):
    """alley security camera on a wall bracket: (x, y) = wall plate centre; the body points down-right by ang.
    new>0: bright fresh screws + scratch marks; rec: blinking red light (accent)."""
    plate = [(x - 60 * s, y - 80 * s), (x + 60 * s, y - 80 * s), (x + 60 * s, y + 80 * s), (x - 60 * s, y + 80 * s)]
    b.fill(plate, 130, seed=seed, rough=.3, fg=True)
    b.stroke(plate + [plate[0]], 2.4 * s, seed + 1, taper=1)
    for k, (sx, sy) in enumerate(((-40, -60), (40, -60), (-40, 60), (40, 60))):
        b.ell(x + sx * s, y + sy * s, 8 * s, 8 * s, 30 + int(200 * new), 'tone', .1, seed + 2 + k, fg=True)
        if new:
            b.ell(x + sx * s - 2 * s, y + sy * s - 2 * s, 3 * s, 3 * s, 255, 'fx', .1, seed + 6 + k)
            b.glow(x + sx * s, y + sy * s, 22 * s, int(120 * new))
    arm = xf([(0, -20), (150, -20), (150, 20), (0, 20)], x, y, s, ang)
    b.fill(arm, 6, seed=seed + 10, rough=.2)
    b.rim(arm, L, 2.4 * s, seed + 11, .3)
    body = xf([(120, -70), (380, -70), (380, 60), (120, 60)], x, y, s, ang)
    b.fill(body, 12, seed=seed + 12, rough=.2)
    b.rim(body, L, 4 * s, seed + 13, .1)
    b.stroke(xf([(130, -48), (370, -48)], x, y, s, ang), 3 * s, seed + 14, 'fx', 170, taper=.3, rough=0)
    hood = xf([(110, -96), (430, -100), (430, -70), (110, -70)], x, y, s, ang)
    b.fill(hood, 0, seed=seed + 15, rough=.2)
    lx, ly = xf([(395, -4)], x, y, s, ang)[0]
    b.ell(lx, ly, 40 * s, 44 * s, 6, 'tone', .2, seed + 16)
    b.ell(lx, ly, 24 * s, 26 * s, 60, 'tone', .2, seed + 17)
    b.ell(lx - 8 * s, ly - 10 * s, 7 * s, 6 * s, 255, 'fx', .1, seed + 18)
    rx, ry = xf([(150, -30)], x, y, s, ang)[0]
    on = rec * (1.0 if (t % 1.0) < .55 else .15)
    b.ell(rx, ry, 9 * s, 9 * s, 255, 'acc', .1, seed + 19)
    b.glow(rx, ry, 40 * s, int(200 * on))
    if new:                                    # fresh drill dust on the brick below
        for k in range(5):
            b.stroke([(x - 50 * s + 25 * k * s, y + 90 * s), (x - 54 * s + 25 * k * s, y + 120 * s)], 2 * s, seed + 30 + k, 'fx', 120, rough=.6)


def ruiz_bust(b, x, y, s=1.0, t=0.0, head_turn=0.0, L=(-1, -0.3), flip=False, seed=521, tone=0, toothpick=True, drip=True):
    """Det. Ruiz: rubber rain cape, sou'wester-style rain hat with a drooping brim, a toothpick that twitches,
    water dripping off the brim, badge on the chest."""
    by = y + math.sin(t * 1.8) * 2.5 * s
    neck = (0, -10)
    C = _part(RUIZ['cape'], x, by, s, flip=flip)
    b.fill(C, tone, seed=seed)
    b.rim(C, L, 3.4 * s, seed + 1)
    for k in range(4):                         # wet sheen running down the cape
        b.stroke(_part([(-160 + 90 * k, 120 + 10 * k), (-170 + 92 * k, 330)], x, by, s, flip=flip), 2 * s, seed + 2 + k, 'fx', 90, rough=.5)
    head = _part(CLERK['head'], x, by, s, head_turn, neck, flip)
    b.fill(head, tone, seed=seed + 8)
    b.rim(head, L, 3 * s, seed + 9)
    cl = _part(RUIZ['collar'], x, by, s, flip=flip)
    b.fill(cl, tone, seed=seed + 10)
    b.rim(cl, L, 2.4 * s, seed + 11)
    for i, nm in enumerate(('crown', 'brim')):
        P = _part(RUIZ[nm], x, by, s, head_turn, neck, flip)
        b.fill(P, tone, seed=seed + 12 + i)
        b.rim(P, L, 2.6 * s, seed + 14 + i)
    bx_, by_ = _part([(-70, 120)], x, by, s, flip=flip)[0]
    b.fill(rot(circle(bx_, by_, 18 * s, 22 * s, 6), .2, (bx_, by_)), 170, seed=seed + 16, rough=.2, fg=True)   # badge
    b.glow(bx_, by_, 12 * s, 90)
    if toothpick:
        mx, my = _part([(86, -68)], x, by, s, head_turn, neck, flip)[0]
        wig = math.sin(t * 3.1) * .25
        d = -1 if flip else 1
        b.stroke([(mx, my), (mx + d * 40 * s * math.cos(-.25 + wig), my + 40 * s * math.sin(-.25 + wig))], 3.2 * s, seed + 17, 'fx', 215, taper=.5, rough=.1)
    if drip:
        for k in range(3):
            ph = (t * .9 + k * .37) % 1.0
            dx_, dy_ = _part([(138 - 40 * k, -150 + 8 * k)], x, by, s, head_turn, neck, flip)[0]
            b.stroke([(dx_, dy_ + ph * 160 * s), (dx_, dy_ + ph * 160 * s + 12 * s)], 2.6 * s, seed + 20 + k, 'fx', 220, rough=0)


def brick_wall(b, x0, y0, x1, y1, bw=120, bh=46, seed=531, tone=58, mortar=24, wet=0.0):
    """running-bond brickwork (px): random tone per brick, dark mortar, optional wet streaks."""
    b.rect(x0, y0, x1, y1, mortar, rough=0, seed=seed)
    rng = np.random.default_rng(seed)
    r = 0
    yy = y0
    while yy < y1:
        off = (bw / 2) * (r % 2)
        xx = x0 - off
        while xx < x1:
            v = int(np.clip(tone + rng.normal(0, 10), 10, 200))
            b.fill([(xx + 4, yy + 4), (xx + bw - 4, yy + 4), (xx + bw - 4, yy + bh - 4), (xx + 4, yy + bh - 4)], v, rough=.5,
                   seed=seed + int(xx * 3 + yy))
            xx += bw
        yy += bh
        r += 1
    if wet:
        for k in range(int(10 * wet)):
            sx = rng.uniform(x0, x1)
            b.stroke([(sx, y0), (sx + rng.uniform(-8, 8), y1)], 1.6, seed + 900 + k, 'fx', 70, rough=.6)


def bullet_hole(b, x, y, s=1.0, dug=0.0, seed=541):
    """a bullet hole in brick: chipped ring, radiating cracks, dark centre; the slug glints inside until dug=1."""
    rng = np.random.default_rng(seed)
    chip = [(x + s * 46 * (1 + .3 * rng.uniform(-1, 1)) * math.cos(a), y + s * 40 * (1 + .3 * rng.uniform(-1, 1)) * math.sin(a))
            for a in np.linspace(0, 6.283, 18, endpoint=False)]
    b.fill(chip, 150, seed=seed, rough=.6, fg=True)
    for k in range(7):
        a = rng.uniform(0, 6.283); ln = rng.uniform(50, 120) * s
        pts = [(x + 30 * s * math.cos(a), y + 30 * s * math.sin(a))]
        for j in range(3):
            a += rng.uniform(-.4, .4)
            pts.append((pts[-1][0] + ln / 3 * math.cos(a), pts[-1][1] + ln / 3 * math.sin(a)))
        b.stroke(pts, 2.4 * s, seed + 10 + k, taper=.2, rough=.4)
    b.ell(x, y, 20 * s * (1 + .4 * dug), 18 * s * (1 + .4 * dug), 0, 'tone', .5, seed + 20)
    if dug < 1:
        b.ell(x + 2 * s, y + 1 * s, 9 * s, 8 * s, 160, 'tone', .2, seed + 21, fg=True)
        b.ell(x - 1 * s, y - 2 * s, 3 * s, 3 * s, int(255 * (1 - dug)), 'fx', .1, seed + 22)
        b.glow(x, y, 26 * s, int(140 * (1 - dug)))
    b.spatter(x, y + 40 * s, 6, 40 * s, seed + 30, 'fx', 2.4 * s)


def slug(b, x, y, s=1.0, ang=0.0, seed=551, L=(-1, -0.6)):
    """a fired .38 slug: the base still round, the nose mushroomed flat and torn from hitting brick."""
    base = [(-60, -26), (20, -26), (24, 26), (-60, 26), (-66, 0)]
    head = [(14, -30), (40, -58), (64, -40), (78, -10), (70, 24), (52, 54), (26, 40), (14, 30)]
    b.fill(xf([(px + 8, py + 10) for px, py in base + head[::-1]], x, y, s, ang), 0, seed=seed)
    for i, P in enumerate((base, head)):
        Q = xf(P, x, y, s, ang)
        b.fill(Q, 150 if i == 0 else 120, seed=seed + 1 + i, rough=.6, fg=True)
        b.stroke(Q + [Q[0]], 2.6 * s, seed + 3 + i, taper=1, rough=.5)
    for k in range(3):   # rifling grooves
        b.stroke(xf([(-50 + 20 * k, -22), (-40 + 20 * k, 22)], x, y, s, ang), 1.8 * s, seed + 6 + k, 'ink', 255, rough=.2)
    b.stroke(xf([(-56, -16), (12, -18)], x, y, s, ang), 3 * s, seed + 10, 'fx', 230, taper=.3, rough=0)
    hx, hy = xf([(-20, -16)], x, y, s, ang)[0]
    b.glow(hx, hy, 40 * s, 150)
