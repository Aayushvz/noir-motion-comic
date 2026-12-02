"""ROOM 409 - Part 1 (noir motion comic demo). Original story.
Every shot start, SFX and impact is keyed to a word via tl.at(...) (word timestamps)."""
import math, os, sys
sys.path.insert(0, os.path.expanduser('~/.claude/skills/noir-motion-comic/engine'))
import noir as N
from noir import Cam, push, ease, ease_out, clamp, lerp, HERO, SEC, HATCH, circle
import props as P
import layouts as LY
from render import Shot

ACCENT = 'amber'                      # one accent per story: the lamp-light amber of room 409
EMPH = {'409', '3:12', 'walter', 'tomorrow', 'gone', 'nobody', 'eleven', 'wet', 'empty'}
DISPLAY = {'threetwelve': '3:12', 'fourohnine': '409'}
VOICE = 'noir narrator (ElevenLabs) - see audio/voice.json'

TTS_TEXT = ("The phone rang at three-twelve in the morning. Room four-oh-nine was calling the front desk. "
            "Nobody had slept in four-oh-nine for eleven years. [pause] I'm Walter, the night clerk at the Hollis Hotel. "
            "I know every key on that wall. The key to four-oh-nine was still on its hook. [pause] I picked up. "
            "Rain on the line. Then a calm voice. \"Check the ledger, Walter.\" [pause] I never told him my name. "
            "I opened the book. The last line was still wet. Room four-oh-nine. Guest: Walter Crane. [pause] That's me. "
            "And the date beside it was tomorrow. [pause] Behind me, the elevator started down. Nobody had called it. "
            "The doors opened on an empty car. [pause] And when I turned back, the key was gone. [pause] "
            "Part two. I take the stairs to four-oh-nine.")

LAMP = (-1, -0.35)        # key light: desk lamp, low front-left
WINDOW = (1, -0.6)        # key light: street window, high right
LABELS = [str(401 + i) for i in range(12)]


# ============================================================================== backgrounds (reused)
def lobby_wall(b, cam, t, light_quad=None, tone=60, seed=1):
    """far: wainscot wall; mid: blind shadows cast from the street window."""
    b.fill(cam.P([(-300, -300), (b.w + 300, -300), (b.w + 300, b.h + 300), (-300, b.h + 300)], .2), tone, rough=0)
    for k in range(9):  # wainscot panel lines (far)
        x = -100 + k * 160
        b.stroke(cam.P([(x, b.h * .62), (x, b.h + 200)], .2), HATCH * 1.4, seed + k, rough=.6)
    b.stroke(cam.P([(-300, b.h * .62), (b.w + 300, b.h * .62)], .2), SEC, seed + 20)
    if light_quad:
        b.blinds(0, 0, 0, 0, slats=8, duty=.5, cast=cam.P(light_quad, .5), val=235, blur=3)


def desk_top(b, cam, y, tone=22, seed=5):
    d = cam.P([(-300, y), (b.w + 300, y), (b.w + 300, b.h + 400), (-300, b.h + 400)], 1.0)
    b.fill(d, tone, seed=seed, rough=.5)
    b.stroke(cam.P([(-300, y), (b.w + 300, y)], 1.0), HERO, seed + 1, taper=.9)
    b.hatch(cam.P([(-300, y + 30), (b.w + 300, y + 30), (b.w + 300, y + 400), (-300, y + 400)], 1.0), 9, 45, HATCH, seed + 2)


# ============================================================================== shots
def s_phone(tl):
    t_rang, t_clock = tl.at('rang'), tl.at('three-twelve')
    t_end = tl.at('room four-oh-nine was')

    def bg(b, t):
        T = t
        cam = push(T, t_end, 1.0, 1.07, dy=(0, -30), cy=b.h * .62)
        lobby_wall(b, cam, T, [(-100, 120), (980, 40), (1060, 860), (-40, 900)], 62)
        # long cast shadow of the phone climbing the wall (hard, from the low lamp)
        b.fill(cam.P([(700, 880), (900, 880), (1240, 330), (930, 280)], .5), 8, seed=7)
        desk_top(b, cam, 870)
        b.soft(cam.P([(120, 880), (1000, 880), (1200, 1300), (-100, 1300)], 1.0), 150, 30)
        ring = 1.0 if (T >= t_rang - .25 and ((T - t_rang + .25) % 1.5) < .9) else 0.0
        P.desk_phone(b, *cam.p(540, 1060, 1.0), 2.3 * cam.k(1.0), T, ring, 0, LAMP, accent_lamp=True)
        # fg: dark ledger corner + pen (1.4x)
        b.fill(cam.P([(-100, 1640), (260, 1600), (300, 1980), (-100, 1980)], 1.4), 0, seed=9)
        b.stroke(cam.P([(700, 1700), (1060, 1560)], 1.4), HERO * 1.5, 10, taper=.4)
        b.motes(cam.P([(150, 880), (950, 880), (1100, 1250), (0, 1250)], 1.0), 22, 11, T)

    def clock(b, t):
        b.rect(0, 0, b.w, b.h, 90, rough=0)
        b.blinds(0, 0, b.w, b.h, 7, .45, .25, 200)
        P.wall_clock(b, b.w / 2, b.h / 2, b.w * .38, 3, 12, t)

    def draw(page, t, dur):
        T = t
        rev = clamp((T - t_clock + .05) / .25)
        LY.inset(page, [bg, clock], T, (610, 300, 1010, 700), rev)
    return Shot('phone', 0.0, t_end, draw, 'cut',
                impacts=[(t_rang, dict(punch=.035, shake=6, flash=None))],
                sfx=[(t_rang, 'BRRRING!', 330, 560, -9, 'paper', 150), (t_rang + 1.5, 'BRRRING!', 360, 700, 7, 'paper', 120)])


def s_switch(tl):
    t0 = tl.at('room four-oh-nine was')
    t1 = tl.at('nobody had slept')

    def top(b, t):
        T = t
        cam = push(T - t0, t1 - t0, 1.0, 1.06)
        b.rect(0, 0, b.w, b.h, 30, rough=0)
        P.switchboard(b, *cam.p(110, 90, .5), 4, 3, 220 * cam.k(.5), 220 * cam.k(.5), lit=8, t=T, labels=LABELS)
        # cords (fg, 1.4) hanging across
        for k, (a, c) in enumerate(((80, 140), (300, 380), (720, 640))):
            b.stroke(cam.P([(a, -20), (a + 40, b.h * .5), (c, b.h + 40)], 1.4), SEC * 1.6, 40 + k)

    def bot(b, t):
        T = t
        cam = push(T - t0, t1 - t0, 1.0, 1.05, dx=(20, -20))
        lobby_wall(b, cam, T, [(500, -100), (1200, -100), (1100, 900), (300, 800)], 55)
        u = ease((T - t0 - .3) / .8)
        P.clerk_bust(b, *cam.p(360, b.h * 1.02, 1.0), 1.55 * cam.k(1.0), T, head_turn=-.16 * u, L=WINDOW)
        b.fill(cam.P([(-100, b.h * .88), (b.w + 100, b.h * .8), (b.w + 100, b.h + 80), (-100, b.h + 80)], 1.4), 0, seed=60)

    def draw(page, t, dur):
        LY.stack2(page, [top, bot], t, .5, (clamp((t - t0 + .1) / .2), clamp((t - t0 - .35) / .25)))
    return Shot('switch', t0, t1, draw, 'whip')


def s_corridor(tl):
    t0, t1 = tl.at('nobody had slept'), tl.at("i'm walter")

    def full(b, t):
        cam = push(t - t0, t1 - t0 + .6, 1.0, 1.16, cy=760)
        P.corridor(b, cam, t, (540, 760), door_glow=.8 + .2 * math.sin(t * 3))
        b.motes(cam.P([(400, 600), (680, 600), (800, 1400), (300, 1400)], .5), 26, 3, t, 1.3)

    def draw(page, t, dur):
        LY.full(page, full, t)
    return Shot('corridor', t0, t1, draw, 'ink', trans_dur=.4)


def s_hotel(tl):
    t0, t1 = tl.at("i'm walter"), tl.at('i know every')

    def top(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.05, dx=(-20, 20))
        P.facade(b, cam, t, lit=((1, 2), (3, 0), (5, 3), (2, 1)), accent_win=(3, 0))
        P.neon_sign(b, *cam.p(860, 170, 1.0), 'HOLLIS', 118 * cam.k(1.0), t, dead=3, flick=1)
        b.rain(t, 150, 14, 2)

    def bot(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.05)
        lobby_wall(b, cam, t, None, 40)
        P.window_blinds(b, *cam.P([(560, 120)], .5)[0], *cam.P([(980, 640)], .5)[0], 9, t)
        b.rain(t, 70, 14, 4, region=cam.P([(560, 120)], .5)[0] + cam.P([(980, 640)], .5)[0], val=120)
        P.clerk_bust(b, *cam.p(300, b.h * 1.05, 1.0), 1.4 * cam.k(1.0), t, .05, LAMP)
        bx, by = P.desk_lamp(b, *cam.p(760, b.h * .98, 1.4), 1.3 * cam.k(1.4))

    def draw(page, t, dur):
        LY.diagonal(page, [top, bot], t, .58, .44, (1, clamp((t - t0 - .5) / .25)))
    return Shot('hotel', t0, t1, draw, 'whip')


def s_keys(tl):
    t0, tk, ts, t1 = tl.at('i know every'), tl.at('the key to'), tl.at('still on its hook'), tl.at('i picked up')

    def top(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.05, dx=(-30, 10))
        b.rect(-50, -50, b.w + 50, b.h + 50, 20, rough=0)
        P.key_wall(b, *cam.p(30, 40, .5), 6, 2, 170 * cam.k(.5), 200 * cam.k(.5), t, (), 8, labels=LABELS, tone_wall=120)
        b.soft([(b.w * .2, 0), (b.w * .5, 0), (b.w * .8, b.h), (0, b.h)], 120, 30)

    def mid(b, t):
        cam = push(t - tk, t1 - tk, 1.0, 1.08, cy=b.h * .4)
        b.rect(-50, -50, b.w + 50, b.h + 50, 14, rough=0)
        b.rect(*cam.p(-50, b.h * .18, .2), *cam.p(b.w + 50, b.h * .2, .2), 150, rough=.5)
        hx, hy = cam.p(b.w * .5, b.h * .36, 1.0)
        b.stroke([(hx, hy - 10), (hx, hy + 20), (hx + 14, hy + 30)], HERO, 5)
        b.glow(hx - 60, hy + 260, 520, 150)            # lamp pool behind the key (drawn first; key occludes it)
        sw = math.sin((t - tk) * 2.2) * .09 * math.exp(-(t - tk) * .4)
        P.key(b, hx, hy + 34, 3.0 * cam.k(1.0), sw, '409', True, 77)

    def bot(b, t):
        cam = push(t - ts, t1 - ts + .5, 1.0, 1.06)
        b.rect(-50, -50, b.w + 50, b.h + 50, 45, rough=0)
        b.blinds(0, 0, b.w, b.h, 5, .4, .6, 220)
        P.clerk_bust(b, *cam.p(330, 820, 1.0), 4.2 * cam.k(1.0), t, 0, LAMP, breath=False)

    def draw(page, t, dur):
        LY.stack3(page, [top, mid, bot], t, (.27, .46, .27),
                  (clamp((t - t0 + .1) / .2), clamp((t - tk + .05) / .2), clamp((t - ts + .05) / .2)))
    return Shot('keys', t0, t1, draw, 'cut')


def s_pickup(tl):
    t0, tr, t1 = tl.at('i picked up'), tl.at('rain on the line'), tl.at('then a calm')

    def full(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.06, cy=1100)
        lobby_wall(b, cam, t, [(-300, 200), (400, 100), (600, 1000), (-200, 1100)], 50)
        desk_top(b, cam, 1240)
        b.soft(cam.P([(200, 1250), (900, 1250), (1100, 1700), (0, 1700)], 1.0), 140, 30)
        lift = ease((t - t0 - .05) / .45)
        R = P.desk_phone(b, *cam.p(560, 1430, 1.0), 1.6 * cam.k(1.0), t, 0, lift, LAMP)
        cx = sum(p[0] for p in R) / len(R); cy = sum(p[1] for p in R) / len(R)
        P.hand(b, cx + 10, cy - 30, 1.45 * cam.k(1.0), -.25 + lift * .15, 0, LAMP)
        b.stroke(cam.P([(-60, 1900), (300, 1700), (500, 1820)], 1.4), HERO * 1.8, 61)  # fg cord loop

    def win(b, t):
        b.rect(0, 0, b.w, b.h, 30, rough=0)
        P.window_blinds(b, 20, 20, b.w - 20, b.h - 20, 6, t, light_tone=150)
        b.rain(t, 120, 10, 6, val=235, splash_y=b.h - 40)

    def draw(page, t, dur):
        LY.inset(page, [full, win], t, (70, 290, 470, 690), clamp((t - tr + .05) / .25))
    return Shot('pickup', t0, t1, draw, 'cut', sfx=[(t0 + .12, 'CLICK', 780, 780, 8, 'paper', 120)])


def s_voice(tl):
    t0, t1 = tl.at('then a calm'), tl.at('i never told')

    def full(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.08, cx=640, cy=700)
        b.rect(-50, -50, b.w + 50, b.h + 50, 70, rough=0)
        b.blinds(0, 0, 0, 0, 10, .5, cast=cam.P([(-200, -100), (1300, 120), (1200, 1500), (-300, 1200)], .5), val=240, blur=3)
        P.clerk_bust(b, *cam.p(700, 1500, 1.0), 3.0 * cam.k(1.0), t, .04, (-1, -.3), flip=True, receiver=True)
        # blind stripes fall across the figure too (subject layer)
        b.blinds(0, 0, 0, 0, 10, .35, cast=cam.P([(-200, 0), (1300, 220), (1200, 1600), (-300, 1300)], 1.0), val=150, blur=2)
        b.fill(cam.P([(-100, 1600), (1200, 1500), (1200, 2100), (-100, 2100)], 1.4), 0, seed=70)

    def draw(page, t, dur):
        LY.full(page, full, t)
    return Shot('voice', t0, t1, draw, 'cut', caption_y=1330)


def s_name(tl):
    t0, t1 = tl.at('i never told'), tl.at('i opened the book')

    def top(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.12, cx=b.w * .55, cy=b.h * .5)
        b.rect(-50, -50, b.w + 50, b.h + 50, 50, rough=0)
        b.blinds(0, 0, b.w, b.h, 6, .45, .4, 230)
        P.clerk_bust(b, *cam.p(260, 1400, 1.0), 6.0 * cam.k(1.0), t, 0, (-1, -.3), breath=False)

    def bot(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.05)
        b.rect(-50, -50, b.w + 50, b.h + 50, 30, rough=0)
        P.switchboard(b, *cam.p(110, 60, .5), 4, 3, 220 * cam.k(.5), 220 * cam.k(.5), lit=8, t=t, labels=LABELS)

    def draw(page, t, dur):
        LY.stack2(page, [top, bot], t, .6, (1, clamp((t - t0 - .6) / .25)))
    return Shot('name', t0, t1, draw, 'cut')


def wet_line(when, big=1.0):
    def fn(b, x, y, w):
        b.text((x + 30 * big, y), '409', 46 * big, 'Caveat', 'acc', 255, 'lm')
        b.text((x + 140 * big, y), 'Walter Crane', 46 * big, 'Caveat', 'ink', 255, 'lm')
        g = (when % 2.2) / 2.2
        b.stroke([(x + 140 * big + g * 260 * big, y - 8 * big), (x + 170 * big + g * 260 * big, y - 12 * big)], 2.4 * big, 3, 'fx', 255, .2, rough=0)
    return fn


def s_book(tl):
    t0, tw, t1 = tl.at('i opened the book'), tl.at('the last line'), tl.at('room four-oh-nine guest')

    def top(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.05)
        b.rect(-50, -50, b.w + 50, b.h + 50, 10, rough=0)
        P.desk_lamp(b, *cam.p(540, 600, 1.0), 2.0 * cam.k(1.0))
        b.motes(cam.P([(300, 330), (780, 330), (1100, 1100), (-20, 1100)], 1.0), 30, 8, t)

    def bot(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.08, cy=b.h * .45)
        b.rect(-50, -50, b.w + 50, b.h + 50, 24, rough=0)
        b.soft([(0, 0), (b.w, 0), (b.w, b.h), (0, b.h)], 90, 60)
        ox, oy = cam.p(60, 170, 1.0)
        P.ledger(b, ox, oy, 960 * cam.k(1.0), 640 * cam.k(1.0), t, 9, 101, last_fn=wet_line(t, cam.k(1.0) * .9))
        P.hand(b, *cam.p(860, 760, 1.4), 1.5 * cam.k(1.4), 2.6, 0, LAMP)

    def draw(page, t, dur):
        LY.diagonal(page, [top, bot], t, .4, .32, (1, clamp((t - t0 - .15) / .2)))
    return Shot('book', t0, t1, draw, 'cut', impacts=[(t0 + .2, dict(punch=.04, shake=7, flash=None))],
                sfx=[(t0 + .2, 'THUD', 300, 1000, -6, 'paper', 140)])


def s_entry(tl):
    t0, t1 = tl.at('room four-oh-nine guest'), tl.at("that's me")

    def full(b, t):
        cam = push(t - t0, t1 - t0 + .4, 1.0, 1.14, cx=560, cy=820)
        b.rect(-60, -60, b.w + 60, b.h + 60, 30, rough=0)
        b.fill(cam.P([(-200, 300), (1300, 260), (1300, 1500), (-200, 1560)], .5), 236, seed=3, fg=True)
        for i in range(7):  # ruled lines (mid)
            y = 420 + i * 150
            b.stroke(cam.P([(-100, y), (1200, y - 6)], .5), 1.8, 20 + i, rough=.4)
            if i < 5:
                b.text(cam.p(160, y - 40, .5), ['Mr. & Mrs. Hale', 'J. Ostrander', 'Rm 212  T. Bly', 'Rm 118  E. Varga', 'Rm 301  K. Moss'][i],
                       40 * cam.k(.5), 'Caveat', 'ink', 255, 'lm')
        wet_line(t, 1.9 * cam.k(1.0))(b, *cam.p(40, 420 + 5 * 150 - 40, 1.0), 900)
        b.hatch(cam.P([(-200, 1180), (1300, 1150), (1300, 1600), (-200, 1600)], .5), 7, 45, HATCH, 9)
        # fg: pen nib shadow (1.4)
        b.fill(cam.P([(1150, 900), (760, 1260), (790, 1290), (1200, 980)], 1.4), 0, seed=12)
        b.soft(cam.P([(0, 300), (700, 300), (1000, 1500), (0, 1500)], .5), 80, 50)

    def draw(page, t, dur):
        LY.full(page, full, t)
    return Shot('entry', t0, t1, draw, 'cut', caption_y=1360)


def s_tomorrow(tl):
    t0, tt, t1 = tl.at("that's me"), tl.at('tomorrow'), tl.at('behind me')

    def panel(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.06)
        b.rect(-50, -50, b.w + 50, b.h + 50, 232, rough=0, fg=True)
        b.text(cam.p(80, 90, .5), 'DATE', 34 * cam.k(.5), 'Oswald', 'ink', 255, 'lm')
        for i in range(4):
            y = 220 + i * 160
            b.stroke(cam.P([(40, y), (b.w - 40, y - 5)], .5), 1.8, 30 + i, rough=.4)
            b.text(cam.p(100, y - 40, .5), ['Nov. 29', 'Nov. 30', 'Dec. 1', ''][i], 44, 'Caveat', 'ink', 255, 'lm')
        b.hatch([(0, b.h * .75), (b.w, b.h * .7), (b.w, b.h), (0, b.h)], 6, 45, HATCH, 40, cross=True)

    def over(page, t):
        u = ease_out((t - tt + .05) / .18) if t >= tt - .05 else 0
        if u <= 0:
            return
        s = .6 + .4 * u
        cx, cy = 540, 860
        page.text((cx + 10, cy + 12), 'Dec. 3', 230 * s, 'Caveat', 'ink', 255, 'mm', -8)
        page.text((cx, cy), 'Dec. 3', 230 * s, 'Caveat', 'acc', 255, 'mm', -8)
        page.stroke(circle(cx, cy + 10, 520 * s, 170 * s), HERO * 1.2, 77, closed=True)  # ink circle breaks the border
        page.spatter(cx + 330 * s, cy - 120 * s, 9, 50, 4, size=5)

    def draw(page, t, dur):
        LY.burst(page, panel, t, over)
    return Shot('tomorrow', t0, t1, draw, 'shatter', trans_dur=.3,
                impacts=[(tt, dict(punch=.07, shake=10, flash='white'))])


def s_elevator(tl):
    t0, t1 = tl.at('behind me'), tl.at('the doors opened')
    ts = tl.at('started down')

    def top(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.05)
        b.rect(-50, -50, b.w + 50, b.h + 50, 40, rough=0)
        b.hatch([(0, 0), (b.w, 0), (b.w, b.h), (0, b.h)], 12, 90, HATCH, 3)
        fl = 4 - 4 * clamp((t - ts) / (t1 - ts + .3))
        P.elevator_dial(b, *cam.p(b.w / 2, b.h * .78, 1.0), 330 * cam.k(1.0), fl)
        b.glow(b.w / 2, b.h * .6, 400, 110)

    def bot(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.04)
        lobby_wall(b, cam, t, [(-200, -100), (500, -100), (700, 800), (-100, 900)], 50)
        u = ease((t - t0 - .2) / .9)
        P.clerk_bust(b, *cam.p(700, b.h * 1.05, 1.0), 1.5 * cam.k(1.0), t, .14 * u, LAMP, flip=True)
        b.fill(cam.P([(-100, b.h * .86), (b.w + 100, b.h * .9), (b.w + 100, b.h + 80), (-100, b.h + 80)], 1.4), 0, seed=60)

    def draw(page, t, dur):
        LY.stack2(page, [top, bot], t, .48, (1, clamp((t - t0 - .4) / .25)), ((0, -60), (0, 60)))
    return Shot('elevator', t0, t1, draw, 'whip', sfx=[(ts + .1, 'CLUNK', 760, 330, 10, 'paper', 120)])


def s_doors(tl):
    t0, t1 = tl.at('the doors opened'), tl.at('and when i turned')
    to = tl.at('opened on an empty')

    def full(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.06, cy=800)
        b.rect(-60, -60, b.w + 60, b.h + 60, 25, rough=0)
        b.hatch(cam.P([(-60, -60), (b.w + 60, -60), (b.w + 60, 1400), (-60, 1400)], .2), 10, 0, HATCH, 2)
        P.elevator_dial(b, *cam.p(540, 300, .5), 120 * cam.k(.5), 0)
        u = clamp((t - to + .1) / .9)
        x0, y0 = cam.p(250, 420, 1.0); x1, y1 = cam.p(830, 1290, 1.0)
        P.doors(b, x0, y0, x1, y1, u, inside_tone=200)
        if u > .2:  # inside the empty car: back wall panels + handrail, lit from above
            b.stroke([(x0 + 40, (y0 + y1) / 2 + 80), (x1 - 40, (y0 + y1) / 2 + 80)], SEC, 9)
            b.glow((x0 + x1) / 2, y0 + 40, 300, 200)
        b.fill(cam.P([(-60, 1290), (b.w + 60, 1290), (b.w + 60, 2000), (-60, 2000)], 1.0), 12, seed=31)
        b.fill(cam.P([(-200, -100), (150, -100), (100, 2100), (-200, 2100)], 1.4), 0, seed=32)  # fg pillar

    def draw(page, t, dur):
        LY.full(page, full, t)
    return Shot('doors', t0, t1, draw, 'cut', sfx=[(to - .05, 'DING!', 820, 360, 9, 'accent', 130)])


def s_gone(tl):
    t0, tg, t1 = tl.at('and when i turned'), tl.at('was gone'), tl.at('part two')

    def panel(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.1, cy=b.h * .45)
        b.rect(-50, -50, b.w + 50, b.h + 50, 14, rough=0)
        P.key_wall(b, *cam.p(-60, 60, .5), 5, 2, 260 * cam.k(.5), 330 * cam.k(.5), t, (7,), None, labels=LABELS, tone_wall=120)
        if t >= tg - .1:  # empty hook still swinging: the only accent left
            hx, hy = cam.p(-60 + 2.5 * 260, 60 + 330 + 40, .5)
            sw = math.sin((t - tg) * 9) * .3 * math.exp(-(t - tg) * 1.5)
            ring = P.circle(0, 0, 22, 22, 20)
            b.stroke(N.xf(ring, hx, hy + 40, 1.0, sw, (0, -40)), 5, 3, 'acc', closed=True, rough=.2)
        b.soft([(b.w * .3, 0), (b.w * .7, 0), (b.w, b.h), (0, b.h)], 110, 40)

    def over(page, t):
        if t >= tg:
            page.spatter(980, 330, 10, 60, 9, size=6)

    def draw(page, t, dur):
        LY.burst(page, panel, t, over, (LY.X0 + 20, 300, LY.X1 - 20, 1250))
    return Shot('gone', t0, t1, draw, 'tear', trans_dur=.3, impacts=[(tg, dict(punch=.06, shake=9, flash='black'))])


def s_part2(tl):
    t0 = tl.at('part two')

    def full(b, t):
        cam = push(t - t0, 4.0, 1.0, 1.08, cy=700)
        P.stairs(b, cam, t)
        rise = ease((t - t0) / 3.0)
        # the stranger is never seen: only his long shadow on the wall, climbing ahead of Walter
        b.soft(cam.P([(380, -100), (1300, -100), (1300, 1600), (380, 1200)], .5), 90, 60)
        P.guest(b, *cam.p(780, 1000 - rise * 160, .5), 1.4 * cam.k(.5), t, 1, 0, rim=False, skew=-.35, stretch=1.25)
        b.ell(*cam.p(560, 160, .5), 16, None, 255, 'acc', .3, 3)  # the bulb on the landing
        b.glow(*cam.p(560, 160, .5), 260, 200)

    def draw(page, t, dur):
        LY.full(page, full, t)
    return Shot('part2', t0, tl.total + 1.6, draw, 'ink', trans_dur=.4,
                boxes=[(t0 + .1, tl.total + 2, 'PART 2  ·  ROOM 409', 540, 380)])


def build(tl):
    return [f(tl) for f in (s_phone, s_switch, s_corridor, s_hotel, s_keys, s_pickup, s_voice, s_name,
                            s_book, s_entry, s_tomorrow, s_elevator, s_doors, s_gone, s_part2)]
