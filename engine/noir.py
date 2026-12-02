"""Noir motion comic engine.

Everything is drawn in code: scenes draw into a Page made of Buffers (tone / ink / accent / light / fx / fg),
then `compose` turns that into a printed-comic frame (45 deg halftone, variable-width rough ink, misregistered
accent plate, paper grain, dust, vignette). Numbers come from references/style_bible.json.

Coordinates passed to drawing calls are always FINAL pixels (1080x1920 space, or panel-local); the buffer
multiplies by the render scale S (2.0 = draw at 2160x3840) internally.
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
BIBLE = json.load(open(os.path.join(SKILL, 'references', 'style_bible.json'), encoding='utf-8'))
FONTS = os.path.join(SKILL, 'fonts')
W, H = BIBLE['frame']['w'], BIBLE['frame']['h']
S = float(os.environ.get('NOIR_SCALE', BIBLE['frame']['render_scale']))
FPS = BIBLE['frame']['fps']
SAFE = BIBLE['frame']['safe']
LB, HT, TX, PN = BIBLE['line'], BIBLE['halftone'], BIBLE['texture'], BIBLE['panels']


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


INK = hexrgb(BIBLE['palette']['ink'])
PAPER = hexrgb(BIBLE['palette']['paper'])
ACCENTS = {k: hexrgb(v) for k, v in BIBLE['palette']['accents'].items()}

# line weights in final px
HERO = LB['hero_frac_of_h'] * H          # ~12.5 px
SEC = LB['secondary_frac_of_h'] * H      # ~6 px
HATCH = LB['hatch_frac_of_h'] * H        # ~2.3 px


# ----------------------------------------------------------------------------------------- easing / maths
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def pop(x, over=0.08):
    """0->1 with overshoot (pop and settle)."""
    x = clamp(x)
    if x < .6:
        return (x / .6) ** 0.7 * (1 + over)
    return 1 + over * (1 - ease((x - .6) / .4))


def lerp(a, b, t):
    return a + (b - a) * t


def rot(pts, ang, pivot=(0, 0)):
    c, s = math.cos(ang), math.sin(ang)
    px, py = pivot
    return [((x - px) * c - (y - py) * s + px, (x - px) * s + (y - py) * c + py) for x, y in pts]


def xf(pts, dx=0, dy=0, sc=1.0, ang=0.0, pivot=(0, 0)):
    """scale+rotate about local origin, then translate."""
    out = rot([(x * sc, y * sc) for x, y in pts], ang, (pivot[0] * sc, pivot[1] * sc)) if ang else [(x * sc, y * sc) for x, y in pts]
    return [(x + dx, y + dy) for x, y in out]


def circle(cx, cy, rx, ry=None, n=48, a0=0, a1=2 * math.pi):
    ry = rx if ry is None else ry
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + (0 if a1 - a0 >= 6.28 else 1))]


def wobble(n, seed, amp, freq=1.0):
    rng = np.random.default_rng(seed & 0xffffffff)
    s = np.arange(n, dtype=np.float32)
    out = np.zeros(n, np.float32)
    for k, f in enumerate((0.045, 0.12, 0.33)):
        out += rng.uniform(.6, 1.0) * np.sin(s * f * freq + rng.uniform(0, 6.283)) / (k + 1)
    return out * amp


def densify(pts, step, closed=False):
    P = np.asarray(pts, np.float32)
    if closed:
        P = np.vstack([P, P[:1]])
    seg = np.diff(P, axis=0)
    L = np.hypot(seg[:, 0], seg[:, 1])
    out = []
    for i in range(len(seg)):
        k = max(1, int(L[i] / step))
        for j in range(k):
            out.append(P[i] + seg[i] * (j / k))
    if not closed:
        out.append(P[-1])
    return np.array(out, np.float32)


def normals(P, closed):
    if closed:
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        T = np.gradient(P, axis=0)
    n = np.hypot(T[:, 0], T[:, 1])[:, None] + 1e-6
    T = T / n
    return np.stack([-T[:, 1], T[:, 0]], 1)


def roughen(pts, closed, seed, boil, amp=1.0, step=4.0):
    """noise-displaced edge (stable per seed) + a small 'boil' jitter that changes at 12 fps."""
    P = densify(pts, step, closed)
    if amp <= 0 or len(P) < 3:
        return P
    N = normals(P, closed)
    d = wobble(len(P), seed, LB['edge_noise_px_at_1080'] * amp, 1.0) + \
        wobble(len(P), seed * 31 + boil * 7919, LB['boil_amp_px_at_1080'] * amp, 2.6)
    return P + N * d[:, None]


# ----------------------------------------------------------------------------------------- buffers
LAYERS = ('tone', 'ink', 'acc', 'fg', 'light', 'fx')


class Buf:
    """A drawing surface. tone: 255 paper .. 0 black (halftoned later). ink: line art alpha. acc: accent alpha.
    fg: fine-pitch halftone mask. light: soft beams/glows (lighten). fx: white ink (rain, rim light, highlights)."""

    def __init__(self, w, h, t=0.0, tone=255, boil=None):
        self.w, self.h, self.t = w, h, t
        self.boil = int(t * LB['boil_fps']) if boil is None else boil
        self.size = (max(1, int(round(w * S))), max(1, int(round(h * S))))
        self.L = {k: Image.new('L', self.size, tone if k == 'tone' else 0) for k in LAYERS}
        self.D = {k: ImageDraw.Draw(v) for k, v in self.L.items()}

    # -- primitives
    def _s(self, pts):
        return [(float(x) * S, float(y) * S) for x, y in pts]

    def fill(self, pts, val=0, layer='tone', rough=1.0, seed=1, fg=False, occlude=None):
        P = roughen(pts, True, seed, self.boil, rough) if rough else np.asarray(pts, np.float32)
        if len(P) < 3:
            return
        self.D[layer].polygon(self._s(P), fill=int(val))
        if occlude is None:
            occlude = layer == 'tone' and val < 160
        if occlude:  # a solid shape blocks light/rain drawn BEHIND it (painter's order)
            self.D['light'].polygon(self._s(P), fill=0)
            self.D['fx'].polygon(self._s(P), fill=0)
        if fg:
            self.D['fg'].polygon(self._s(P), fill=255)

    def rect(self, x0, y0, x1, y1, val=0, layer='tone', rough=1.0, seed=1, fg=False):
        self.fill([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], val, layer, rough, seed, fg)

    def ell(self, cx, cy, rx, ry=None, val=0, layer='tone', rough=1.0, seed=1, fg=False):
        self.fill(circle(cx, cy, rx, ry), val, layer, rough, seed, fg)

    def stroke(self, pts, w=None, seed=1, layer='ink', val=255, taper=None, bias=0.0, closed=False, rough=1.0, pool=True):
        """Variable-width brush line: tapers at ends, thicker on the shadow side (bias>0 = left of travel)."""
        w = SEC if w is None else w
        taper = LB['end_taper_min'] if taper is None else taper
        if closed:  # split ring into overlapping open strokes at full width
            P = densify(pts, 4, True)
            n = len(P)
            for k in range(4):
                a, b = k * n // 4, min(n, (k + 1) * n // 4 + 3)
                seg = np.vstack([P[a:b], P[:3]]) if b >= n else P[a:b]
                self.stroke(seg, w, seed + k, layer, val, 1.0, bias, False, rough, pool)
            return
        P = densify(pts, 3.0, False)
        n = len(P)
        if n < 2:
            return
        N = normals(P, False)
        if rough:
            P = P + N * (wobble(n, seed, LB['edge_noise_px_at_1080'] * .6 * rough) +
                         wobble(n, seed * 13 + self.boil * 104729, LB['boil_amp_px_at_1080'] * .8 * rough, 2.2))[:, None]
        s = np.linspace(0, 1, n)
        e = np.clip(np.minimum(s, 1 - s) / 0.2, 0, 1)
        prof = taper + (1 - taper) * np.sin(e * np.pi / 2)
        ww = w * prof * (1 + 0.22 * wobble(n, seed + 3, 1, 0.8))
        left = P + N * (ww * (1 + bias) / 2)[:, None]
        right = P - N * (ww * (1 - bias) / 2)[:, None]
        poly = np.vstack([left, right[::-1]])
        self.D[layer].polygon(self._s(poly), fill=int(val))
        if pool and w > 3 and len(pts) > 2:  # ink pooling at joins
            for x, y in list(pts)[1:-1]:
                r = w * .55
                self.D[layer].ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=int(val))

    def lines(self, segs, w=None, seed=1, layer='ink', val=255, taper=None, rough=1.0):
        for i, sg in enumerate(segs):
            self.stroke(sg, w, seed + i * 17, layer, val, taper, 0, False, rough, False)

    def hatch(self, pts, spacing=None, angle=45, w=None, seed=1, cross=False, layer='ink', jitter=1.0):
        """Hatching clipped to a polygon; cross adds the 135 deg layer (deepest shadows only)."""
        spacing = LB['hatch_spacing_px_at_1080'] if spacing is None else spacing
        w = HATCH if w is None else w
        mask = Image.new('L', self.size, 0)
        ImageDraw.Draw(mask).polygon(self._s(roughen(pts, True, seed, self.boil, .8)), fill=255)
        bb = mask.getbbox()
        if not bb:
            return
        tmp = Image.new('L', self.size, 0)
        d = ImageDraw.Draw(tmp)
        rng = np.random.default_rng(seed)
        for ang in ([angle, angle + 90] if cross else [angle]):
            a = math.radians(ang)
            dx, dy = math.cos(a), math.sin(a)
            cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
            R = math.hypot(bb[2] - bb[0], bb[3] - bb[1]) / 2 + 4
            k = int(R / (spacing * S)) + 1
            for i in range(-k, k + 1):
                off = i * spacing * S + rng.uniform(-.8, .8) * jitter * S
                ox, oy = cx - dy * off, cy + dx * off
                j0, j1 = rng.uniform(-.15, .05) * R, rng.uniform(-.05, .15) * R
                d.line([(ox - dx * (R + j0), oy - dy * (R + j0)), (ox + dx * (R + j1), oy + dy * (R + j1))],
                       fill=255, width=max(1, int(round(w * S * rng.uniform(.75, 1.2)))))
        tmp = ImageChops.multiply(tmp, mask)
        self.L[layer] = ImageChops.lighter(self.L[layer], tmp)
        self.D[layer] = ImageDraw.Draw(self.L[layer])

    def soft(self, pts, val=200, blur=24, layer='light'):
        """Soft volumetric shape (light beams, fog, smoke): the only place gradients are allowed."""
        tmp = Image.new('L', self.size, 0)
        ImageDraw.Draw(tmp).polygon(self._s(pts), fill=int(val))
        tmp = tmp.filter(ImageFilter.GaussianBlur(blur * S))
        self.L[layer] = ImageChops.lighter(self.L[layer], tmp)
        self.D[layer] = ImageDraw.Draw(self.L[layer])

    def glow(self, cx, cy, r, val=200, layer='light'):
        self.soft(circle(cx, cy, r * .5), val, r * .45, layer)

    def motes(self, region, n=30, seed=5, t=None, size=1.6, val=230):
        """floating dust inside a light shaft (region polygon)."""
        t = self.t if t is None else t
        rng = np.random.default_rng(seed)
        xs = [p[0] for p in region]; ys = [p[1] for p in region]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        mask = Image.new('L', self.size, 0)
        ImageDraw.Draw(mask).polygon(self._s(region), fill=255)
        tmp = Image.new('L', self.size, 0)
        d = ImageDraw.Draw(tmp)
        for i in range(n):
            bx, by = rng.uniform(x0, x1), rng.uniform(y0, y1)
            ph = rng.uniform(0, 6.28)
            x = bx + 14 * math.sin(t * .4 + ph)
            y = by - (t * rng.uniform(4, 12)) % (y1 - y0 + 1) + 8 * math.cos(t * .3 + ph)
            if y < y0:
                y += (y1 - y0)
            r = size * rng.uniform(.6, 1.5) * S
            d.ellipse([x * S - r, y * S - r, x * S + r, y * S + r], fill=val)
        tmp = ImageChops.multiply(tmp, mask)
        self.L['fx'] = ImageChops.lighter(self.L['fx'], tmp)
        self.D['fx'] = ImageDraw.Draw(self.L['fx'])

    def rain(self, t=None, n=140, angle=12, seed=9, region=None, val=210, speed=1.0, splash_y=None):
        """two speeds of diagonal streaks + small splash marks."""
        t = self.t if t is None else t
        rng = np.random.default_rng(seed)
        x0, y0, x1, y1 = region or (0, 0, self.w, self.h)
        a = math.radians(angle)
        d = self.D['fx']
        for layer_i, (cnt, sp, ln, wd) in enumerate(((n, 2600, 70, 1.6), (n // 2, 1500, 38, 1.0))):
            for i in range(cnt):
                bx, by = rng.uniform(x0 - 200, x1), rng.uniform(y0, y1)
                yy = (by + t * sp * speed - y0) % (y1 - y0 + 120) + y0 - 60
                xx = bx + (yy - by) * math.tan(a)
                L = ln * rng.uniform(.6, 1.3)
                d.line([(xx * S, yy * S), ((xx - L * math.sin(a)) * S, (yy - L * math.cos(a)) * S)],
                       fill=int(val * (1 if layer_i == 0 else .7)), width=max(1, int(wd * S)))
        if splash_y is not None:
            fr = int(t * 30)
            for i in range(26):
                r2 = np.random.default_rng(seed * 1000 + fr // 2 * 37 + i)
                sx = r2.uniform(x0, x1)
                sy = splash_y + r2.uniform(-6, 18)
                d.arc([(sx - 7) * S, (sy - 4) * S, (sx + 7) * S, (sy + 3) * S], 190, 350, fill=val, width=int(1.4 * S))

    def rim(self, pts, light=(-1, 0), w=2.6, seed=3, thresh=0.25):
        """rim light on ONE edge: white stroke on the outline segments facing the light."""
        P = densify(pts, 3, True)
        N = normals(P, True)
        # outward normal: polygon orientation agnostic -> pick sign by centroid
        c = P.mean(0)
        sgn = np.sign(((P - c) * N).sum(1))[:, None]
        N = N * sgn
        lx, ly = light
        ln = math.hypot(lx, ly) or 1
        face = (N[:, 0] * lx + N[:, 1] * ly) / ln > thresh
        runs, cur = [], []
        for i in range(len(P)):
            if face[i]:
                cur.append(P[i] - N[i] * w * .4)
            elif len(cur) > 3:
                runs.append(cur); cur = []
            else:
                cur = []
        if len(cur) > 3:
            runs.append(cur)
        for k, r in enumerate(runs):
            self.stroke(r, w, seed + k, 'fx', 255, 0.1, 0, False, .6, False)

    def spatter(self, x, y, n=6, spread=40, seed=4, layer='ink', size=3.0):
        rng = np.random.default_rng(seed)
        for i in range(n):
            r = size * rng.uniform(.3, 1.2) * S
            px, py = (x + rng.normal(0, spread)) * S, (y + rng.normal(0, spread * .6)) * S
            self.D[layer].ellipse([px - r, py - r, px + r, py + r], fill=255)

    def text(self, xy, s, size=40, font='Oswald', layer='ink', val=255, anchor='mm', angle=0):
        f = ImageFont.truetype(os.path.join(FONTS, font + '.ttf'), int(size * S))
        if not angle:
            self.D[layer].text((xy[0] * S, xy[1] * S), s, font=f, fill=val, anchor=anchor)
            return
        bb = f.getbbox(s)
        tw, th = bb[2] - bb[0] + 20, bb[3] - bb[1] + 20
        tmp = Image.new('L', (tw * 2, th * 2), 0)
        ImageDraw.Draw(tmp).text((tw, th), s, font=f, fill=val, anchor='mm')
        tmp = tmp.rotate(angle, resample=Image.BICUBIC)
        self.L[layer].paste(tmp, (int(xy[0] * S - tw), int(xy[1] * S - th)), tmp)

    def blinds(self, x0, y0, x1, y1, slats=9, duty=.55, skew=0.0, val=255, layer='light', blur=2.5, cast=None):
        """venetian-blind light: bright bars (into light) optionally projected as a skewed quad `cast`."""
        bars = []
        for i in range(slats):
            a = i / slats
            b = a + duty / slats
            bars.append((a, b))
        for a, b in bars:
            if cast:  # cast: 4 corners (tl,tr,br,bl) of the projected window
                tl, tr, br, bl = cast
                def P(u, v):
                    top = (lerp(tl[0], tr[0], u), lerp(tl[1], tr[1], u))
                    bot = (lerp(bl[0], br[0], u), lerp(bl[1], br[1], u))
                    return (lerp(top[0], bot[0], v), lerp(top[1], bot[1], v))
                q = [P(0, a), P(1, a), P(1, b), P(0, b)]
            else:
                h = y1 - y0
                q = [(x0 + skew * a * h, y0 + a * h), (x1 + skew * a * h, y0 + a * h), (x1 + skew * b * h, y0 + b * h), (x0 + skew * b * h, y0 + b * h)]
            self.soft(q, val, blur, layer)


# ----------------------------------------------------------------------------------------- camera
class Cam:
    """Parallax camera. depth factors: far .2, mid .5, subject 1, fg 1.4 (style bible)."""

    def __init__(self, cx=W / 2, cy=H / 2, zoom=1.0, dx=0.0, dy=0.0):
        self.cx, self.cy, self.zoom, self.dx, self.dy = cx, cy, zoom, dx, dy

    def k(self, depth):
        return 1 + (self.zoom - 1) * depth

    def P(self, pts, depth=1.0):
        z = self.k(depth)
        return [((x - self.cx) * z + self.cx + self.dx * depth, (y - self.cy) * z + self.cy + self.dy * depth) for x, y in pts]

    def p(self, x, y, depth=1.0):
        return self.P([(x, y)], depth)[0]

    def L(self, v, depth=1.0):
        return v * self.k(depth)


def push(t, dur, z0=1.0, z1=1.05, dx=(0, 0), dy=(0, 0), cx=W / 2, cy=H / 2):
    u = ease(t / max(dur, 1e-3))
    return Cam(cx, cy, lerp(z0, z1, u), lerp(dx[0], dx[1], u), lerp(dy[0], dy[1], u))


# ----------------------------------------------------------------------------------------- page / panels
def cut_corners(x0, y0, x1, y1, seed):
    rng = np.random.default_rng(seed)
    a, b = PN['corner_cut_px']
    c = [rng.uniform(a, b) for _ in range(4)]
    return [(x0 + c[0], y0), (x1 - c[1], y0), (x1, y0 + c[1]), (x1, y1 - c[2]), (x1 - c[2], y1), (x0 + c[3], y1), (x0, y1 - c[3]), (x0, y0 + c[0])]


class Page(Buf):
    def __init__(self, t, paper=True):
        super().__init__(W, H, t, 255 if paper else 0)
        self.borders = []

    def panel(self, poly, fn, t, reveal=1.0, slide=(0, 0), border=True, seed=7, cut=True):
        """poly: [x0,y0,x1,y1] rect or polygon list (page coords). fn(buf, t) draws in panel-local coords."""
        if reveal <= 0:
            return
        if len(poly) == 4 and not isinstance(poly[0], (tuple, list)):
            x0, y0, x1, y1 = poly
            shape = cut_corners(x0, y0, x1, y1, seed) if cut else [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        else:
            shape = list(poly)
        u = ease_out(reveal)
        ox, oy = slide[0] * (1 - u), slide[1] * (1 - u)
        shape = [(x + ox, y + oy) for x, y in shape]
        xs = [p[0] for p in shape]; ys = [p[1] for p in shape]
        bx0, by0, bx1, by1 = math.floor(min(xs)), math.floor(min(ys)), math.ceil(max(xs)), math.ceil(max(ys))
        b = Buf(bx1 - bx0, by1 - by0, t, 255, self.boil)
        fn(b, t)
        mask = Image.new('L', self.size, 0)
        ImageDraw.Draw(mask).polygon(self._s(shape), fill=255)
        off = (int(round(bx0 * S)), int(round(by0 * S)))
        for k in LAYERS:
            canvas = Image.new('L', self.size, 255 if k == 'tone' else 0)
            canvas.paste(b.L[k], off)
            self.L[k].paste(canvas, (0, 0), mask)
            self.D[k] = ImageDraw.Draw(self.L[k])
        if border:
            self.borders.append(shape)

    def full(self, fn, t):
        self.panel([-40, -40, W + 40, H + 40], fn, t, border=False, cut=False)


# ----------------------------------------------------------------------------------------- compositing
_SPOT, _LUT, _GRAIN = {}, None, {}


def _spot(pitch_px):
    key = round(pitch_px, 3)
    if key not in _SPOT:
        w, h = int(W * S), int(H * S)
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        u = (x + y) * 0.70710678
        v = (x - y) * 0.70710678
        f = 2 * np.pi / pitch_px
        _SPOT[key] = ((np.cos(u * f) + np.cos(v * f)) * 0.5).astype(np.float32)
    return _SPOT[key]


def _lut():
    global _LUT
    if _LUT is None:
        g = np.linspace(0, 2 * np.pi, 256, endpoint=False)
        u, v = np.meshgrid(g, g)
        sp = np.sort(((np.cos(u) + np.cos(v)) * .5).ravel())
        k = np.linspace(0, 1, 256)
        idx = np.clip(((1 - k) * (sp.size - 1)).astype(int), 0, sp.size - 1)
        _LUT = sp[idx].astype(np.float32)  # coverage k -> threshold
    return _LUT


def halftone(tone_u8, pitch_px, origin=(0, 0)):
    """round dots on a 45 deg grid; coverage = darkness. returns ink coverage 0..1 (float32)."""
    k = 255 - tone_u8
    thr = _lut()[k]
    x0, y0 = origin
    sp = _spot(pitch_px)[y0:y0 + tone_u8.shape[0], x0:x0 + tone_u8.shape[1]]
    aa = (np.pi / pitch_px) * HT['edge_aa_px'] * S * .9
    cov = np.clip((sp - thr) / aa + .5, 0, 1)
    kf = k.astype(np.float32) / 255
    cov[kf >= 1 - HT['solid_black_below_tone']] = 1
    cov[kf <= 1 - HT['paper_above_tone']] = 0
    return cov


def _grain(i):
    if i not in _GRAIN:
        rng = np.random.default_rng(1000 + i)
        n = rng.normal(0, 1, (H, W)).astype(np.float32)
        fib = Image.fromarray(np.uint8(np.clip(rng.normal(128, 60, (H // 6, W // 6)), 0, 255))).resize((W, H), Image.BICUBIC)
        fib = (np.asarray(fib, np.float32) / 255 - .5)
        _GRAIN[i] = (n * TX['grain_strength'] * .5 + fib * TX['fibre_strength']).astype(np.float32)
    return _GRAIN[i]


_VIG = None


def _vignette():
    global _VIG
    if _VIG is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot((x - W / 2) / (W / 2), (y - H / 2) / (H / 2)) / 1.414
        _VIG = (1 - TX['vignette_corner_darken'] * np.clip((r - .35) / .65, 0, 1) ** 1.6)[..., None].astype(np.float32)
    return _VIG


def compose(page, accent='amber', frame_idx=0, seed=0, misreg=True):
    """Bible order: paper/tone -> halftone -> light shafts -> rain/fx -> ink lines -> accent (misregistered)
    -> borders -> [downscale] -> paper grain -> dust -> vignette. Returns PIL RGB 1080x1920."""
    tone = np.asarray(page.L['tone'], np.uint8)
    lit = page.L['light'].getbbox()
    if lit:  # light prints as dot density (comic), plus a faint additive glow below
        lf = np.asarray(page.L['light'], np.float32) / 255
        tf = tone.astype(np.float32)
        tone = np.clip(tf + (255 - tf) * np.clip(lf * 1.5, 0, 1) * .92, 0, 255).astype(np.uint8)
    fg = np.asarray(page.L['fg'], np.float32) / 255
    pf, pb = HT['pitch_fg_px_at_1080'] * S, HT['pitch_bg_px_at_1080'] * S
    cov = halftone(tone, pb)
    fb = page.L['fg'].getbbox()
    if fb:
        x0, y0, x1, y1 = fb
        sub = halftone(tone[y0:y1, x0:x1], pf, (x0, y0))
        ff = fg[y0:y1, x0:x1]
        cov[y0:y1, x0:x1] = cov[y0:y1, x0:x1] * (1 - ff) + sub * ff
    cov = cov[..., None]
    ink_col = np.broadcast_to(INK, tone.shape + (3,)).copy()
    ink_col[tone < 4] = 0
    rgb = PAPER * (1 - cov) + ink_col * cov
    if lit:
        light = np.asarray(page.L['light'], np.float32)[..., None] / 255 * BIBLE['lighting']['beam_opacity'] * .55
        rgb += (PAPER - rgb) * np.clip(light, 0, 1)
    if page.L['fx'].getbbox():
        fx = np.asarray(page.L['fx'], np.float32)[..., None] / 255
        rgb += (PAPER * .97 - rgb) * fx
    ink = np.asarray(page.L['ink'], np.float32)[..., None] / 255
    rgb += (INK - rgb) * ink
    acc = page.L['acc']
    if acc.getbbox():
        if misreg:
            mx, my = TX['misregistration_px_at_1080']
            acc = ImageChops.offset(acc, int(mx * S), int(my * S))
        a = np.asarray(acc, np.float32)[..., None] / 255
        rgb = rgb * (1 - a) + ACCENTS[accent] * a
    img = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)))
    if page.borders:
        bd = Image.new('L', page.size, 0)
        tmpb = Buf(W, H, page.t, 0, page.boil)
        for i, sh in enumerate(page.borders):
            tmpb.stroke(sh, PN['border_px'], 50 + i * 7, 'ink', 255, 1.0, 0, True, .8)
        bd = tmpb.L['ink']
        img = Image.composite(Image.new('RGB', page.size, tuple(int(c) for c in INK)), img, bd)
    img = img.resize((W, H), Image.LANCZOS)
    arr = np.asarray(img, np.float32)
    g = _grain(0 if not TX['grain_fps'] else int(frame_idx / (FPS / TX['grain_fps'])) % 6)
    arr = arr * (1 + g[..., None])
    # dust & scratches (paper layer; captions are drawn later so they stay clean)
    rng = np.random.default_rng(seed * 7 + frame_idx // 2)
    out = Image.fromarray(np.uint8(np.clip(arr * _vignette(), 0, 255)))
    d = ImageDraw.Draw(out)
    lo, hi = TX['dust_per_frame']
    for i in range(int(rng.integers(lo, hi + 1))):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(.6, 1.8)
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(c) for c in (PAPER if rng.random() < .6 else INK)))
    if rng.random() < TX['scratch_chance']:
        x, y = rng.uniform(80, W - 80), rng.uniform(100, H - 400)
        col = tuple(int(c * .8) for c in PAPER)
        d.line([(x, y), (x + rng.uniform(-4, 4), y + rng.uniform(60, 240))], fill=col, width=1)
    return out


# ----------------------------------------------------------------------------------------- camera fx (final res)
def impact_fx(img, dt, seed=0, punch=0.06, shake=8, flash='white'):
    """dt: seconds since impact. flash 2-4 frames, zoom punch, decaying shake with 4-subframe blur."""
    if dt < 0 or dt > .5:
        return img
    f = dt * FPS
    if f < 3 and flash:
        col = (241, 237, 228) if flash == 'white' else (0, 0, 0)
        return Image.blend(img, Image.new('RGB', img.size, col), .85 if f < 2 else .45)
    rng = np.random.default_rng(seed + int(f))
    decay = math.exp(-(f - 3) / 4.0)
    z = 1 + punch * decay
    subs = []
    for s in range(4):  # sub-frame motion blur for the fast move
        ds = decay * (1 - s * .12)
        ox, oy = rng.normal(0, shake * ds), rng.normal(0, shake * ds)
        zz = 1 + punch * ds
        w2, h2 = int(W * zz), int(H * zz)
        im = img.resize((w2, h2), Image.BILINEAR)
        l, t_ = int((w2 - W) / 2 - ox), int((h2 - H) / 2 - oy)
        l = clamp(l, 0, w2 - W); t_ = clamp(t_, 0, h2 - H)
        subs.append(np.asarray(im.crop((int(l), int(t_), int(l) + W, int(t_) + H)), np.float32))
    return Image.fromarray(np.uint8(sum(subs) / 4))


def whip(a, b, u, direction=1):
    """whip-pan between two final frames with horizontal motion blur. u: 0..1"""
    off = int(ease(u) * W) * direction
    canvas = Image.new('RGB', (W, H))
    canvas.paste(a, (-off, 0)); canvas.paste(b, (W * direction - off, 0))
    arr = np.asarray(canvas, np.float32)
    amt = int(120 * math.sin(u * math.pi)) + 1
    acc = np.zeros_like(arr)
    for k in range(8):
        acc += np.roll(arr, int((k - 3.5) / 7 * amt), axis=1)
    return Image.fromarray(np.uint8(acc / 8))


def _torn_mask(u, seed, kind):
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    rng = np.random.default_rng(seed)
    if kind == 'tear':  # jagged diagonal rip sweeping across
        x = lerp(-W * .6, W * 1.6, ease(u))
        pts = []
        for i in range(41):
            y = H * i / 40
            pts.append((x - y * .35 + rng.uniform(-28, 28), y))
        d.polygon(pts + [(-W, H), (-W, 0)], fill=255)
    elif kind == 'shatter':  # radial shards
        cx, cy = W / 2, H * .45
        n = 14
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            r = (ease(u) * 1.25 - rng.uniform(0, .25)) * H
            if r > 0:
                d.polygon([(cx, cy), (cx + r * math.cos(a0), cy + r * math.sin(a0)), (cx + r * math.cos(a1), cy + r * math.sin(a1))], fill=255)
    else:  # ink bleed: noisy expanding blot
        cx, cy = W / 2, H * .45
        r0 = ease(u) * H * .9
        pts = [(cx + (r0 * (1 + .18 * math.sin(a * 7 + seed) + .1 * math.sin(a * 13))) * math.cos(a),
                cy + (r0 * (1 + .18 * math.sin(a * 7 + seed) + .1 * math.sin(a * 13))) * math.sin(a)) for a in np.linspace(0, 6.283, 120)]
        d.polygon(pts, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(3))
    return m


def reveal(a, b, u, kind='tear', seed=3):
    """tear / shatter / ink transitions; an ink edge rides the boundary."""
    m = _torn_mask(u, seed, kind)
    out = Image.composite(b, a, m)
    if kind == 'ink':
        edge = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(15)), m)
        out = Image.composite(Image.new('RGB', (W, H), (10, 10, 12)), out, edge)
    else:
        edge = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(9)), m)
        out = Image.composite(Image.new('RGB', (W, H), (241, 237, 228)), out, edge)
    return out


# ----------------------------------------------------------------------------------------- lettering
def _font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name + '.ttf'), int(size))


def sfx(img, text, x, y, dt, size=150, angle=-8, color='paper', accent='amber', font='Bangers', life=1.1):
    """hand-lettered SFX popping in on its timestamp (8% overshoot), fading late. dt = t - t_sound."""
    if dt < 0 or dt > life:
        return img
    sc = pop(dt / (6 / FPS), BIBLE['sfx_lettering']['pop_overshoot'])
    if dt > life - .2:
        sc *= 1 - (dt - (life - .2)) / .2 * .15
    f = _font(font, size)
    bb = f.getbbox(text, stroke_width=10)
    tw, th = bb[2] - bb[0] + 60, bb[3] - bb[1] + 60
    lay = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    fill = tuple(int(c) for c in (ACCENTS[accent] if color == 'accent' else PAPER)) + (255,)
    d.text((tw / 2 + 9, th / 2 + 9), text, font=f, fill=(10, 10, 12, 255), anchor='mm', stroke_width=10, stroke_fill=(10, 10, 12, 255))
    d.text((tw / 2, th / 2), text, font=f, fill=fill, anchor='mm', stroke_width=10, stroke_fill=(10, 10, 12, 255))
    lay = lay.rotate(angle, resample=Image.BICUBIC, expand=True)
    lay = lay.resize((max(1, int(lay.width * sc)), max(1, int(lay.height * sc))), Image.LANCZOS)
    img = img.copy()
    img.paste(lay, (int(x - lay.width / 2), int(y - lay.height / 2)), lay)
    return img


def caption_box(img, text, x, y, size=34, w=None, angle=0):
    """atmospheric narration box (paper box, ink text) e.g. 'PART 2'."""
    f = _font('Oswald', size)
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    pw, ph = (w or tw + 44), th + 34
    lay = Image.new('RGBA', (pw + 20, ph + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([8, 8, pw + 12, ph + 12], fill=(10, 10, 12, 255))
    d.rectangle([2, 2, pw, ph], fill=(241, 237, 228, 255), outline=(10, 10, 12, 255), width=5)
    d.text((pw / 2 + 1, ph / 2 + 1), text, font=f, fill=(10, 10, 12, 255), anchor='mm')
    if angle:
        lay = lay.rotate(angle, resample=Image.BICUBIC, expand=True)
    img = img.copy()
    img.paste(lay, (int(x - lay.width / 2), int(y - lay.height / 2)), lay)
    return img


# ----------------------------------------------------------------------------------------- subtitles
def group_words(words, max_words=5, max_chars=24, gap=0.38):
    """chunk word timings into caption groups (3-6 words, <=2 lines)."""
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        txt = ' '.join(x['text'] for x in cur)
        end_punct = w['text'][-1:] in '.?!:'
        brk = nxt is None or len(cur) >= max_words or end_punct or (nxt['start'] - w['end'] > gap) or \
            len(txt + ' ' + nxt['text']) > max_chars * 2
        if w['text'][-1:] in ',;' and len(cur) >= 3:
            brk = True
        if brk:
            groups.append(cur); cur = []
    # merge tiny 1-word tails into previous group when it fits
    out = []
    for g in groups:
        if out and len(g) == 1 and len(out[-1]) < 5 and out[-1][-1]['text'][-1:] not in '.?!' and \
                len(' '.join(x['text'] for x in out[-1] + g)) <= max_chars * 2:
            out[-1] = out[-1] + g
        else:
            out.append(g)
    return out


def _layout_lines(group, f, maxw):
    lines, cur = [], []
    for w in group:
        test = cur + [w]
        if cur and f.getlength(' '.join(x['text'] for x in test).upper()) > maxw:
            lines.append(cur); cur = [w]
        else:
            cur = test
    if cur:
        lines.append(cur)
    if len(lines) == 1 and len(group) >= 4:  # balance into two lines for readability
        n = len(group)
        best = min(range(1, n), key=lambda k: abs(f.getlength(' '.join(x['text'] for x in group[:k])) - f.getlength(' '.join(x['text'] for x in group[k:]))))
        lines = [group[:best], group[best:]]
    return lines


def subtitles(img, groups, t, accent='amber', emph=(), cy=None):
    sb = BIBLE['subtitles']
    cy = cy or sb['center_y']
    for gi, g in enumerate(groups):
        start = g[0]['start'] - .05
        end = groups[gi + 1][0]['start'] - .05 if gi + 1 < len(groups) else g[-1]['end'] + .6
        end = min(end, g[-1]['end'] + 1.2)
        if start <= t < end:
            break
    else:
        return img
    size = sb['size_px']
    f = _font(sb['font'], size)
    fe = _font(sb['font'], int(size * 1.1))
    maxw = SAFE['x1'] - SAFE['x0'] - 80
    lines = _layout_lines(g, f, maxw)
    img = img.copy()
    d = ImageDraw.Draw(img)
    lh = size * 1.12
    y0 = cy - lh * (len(lines) - 1) / 2
    acc = tuple(int(c) for c in ACCENTS[accent])
    sp = f.getlength(' ') * .8 + sb['tracking']
    for li, line in enumerate(lines):
        toks = [(w, w['text'].upper(), fe if w['text'].strip('.,!?:;"\'').lower() in emph else f) for w in line]
        tw = sum(ff.getlength(s) for _, s, ff in toks) + sp * (len(toks) - 1)
        x = W / 2 - tw / 2
        y = y0 + li * lh
        for w, s, ff in toks:
            active = w['start'] - .03 <= t < w['end'] + .05
            col = acc if active else (241, 237, 228)
            sh = sb['shadow_px'][0]
            d.text((x + sh, y + sh), s, font=ff, fill=(10, 10, 12), anchor='lm', stroke_width=sb['outline_px'], stroke_fill=(10, 10, 12))
            d.text((x, y), s, font=ff, fill=col, anchor='lm', stroke_width=sb['outline_px'], stroke_fill=(10, 10, 12))
            x += ff.getlength(s) + sp
    return img


def srt(groups, path, display=lambda s: s):
    def ts(x):
        ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    with open(path, 'w', encoding='utf-8') as fh:
        for i, g in enumerate(groups):
            end = groups[i + 1][0]['start'] - .05 if i + 1 < len(groups) else g[-1]['end'] + .6
            fh.write(f"{i + 1}\n{ts(max(0, g[0]['start'] - .05))} --> {ts(min(end, g[-1]['end'] + 1.2))}\n{' '.join(display(w['text']) for w in g)}\n\n")
