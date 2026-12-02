"""<TITLE> - Part <N>. Copy to ~/Downloads/faceless/noir-<slug>/story.py. See noir-room-409/story.py for a full example."""
import math, os, sys
sys.path.insert(0, os.path.expanduser('~/.claude/skills/noir-motion-comic/engine'))
import noir as N
from noir import Cam, push, ease, ease_out, clamp, lerp, HERO, SEC, HATCH, circle
import props as P
import layouts as LY
from render import Shot

ACCENT = 'blood'                 # blood | amber | teal - one per story, same across all parts
EMPH = set()                     # caption words to emphasise (names, numbers, shock words), lowercase
DISPLAY = {}                     # spoken -> caption, keys normalised: {'fourohnine': '409'}
TTS_TEXT = "Write the approved narration here. [pause] Use pauses before reveals."


def s_open(tl):
    t0, t1 = 0.0, tl.total + 1.5

    def full(b, t):
        cam = push(t - t0, t1 - t0, 1.0, 1.05)
        b.rect(-50, -50, b.w + 50, b.h + 50, 40, rough=0)          # far
        b.blinds(0, 0, 0, 0, 8, .5, cast=cam.P([(-100, 100), (900, 40), (1000, 900), (0, 950)], .5), val=230)  # mid light
        P.guest(b, *cam.p(540, 1000, 1.0), 1.2, t)                  # subject
        b.rain(t)                                                    # ambient
        b.fill(cam.P([(-100, 1500), (1200, 1450), (1200, 2100), (-100, 2100)], 1.4), 0)  # fg
    return Shot('open', t0, t1, lambda page, t, d: LY.full(page, full, t), 'cut')


def build(tl):
    return [s_open(tl)]
