"""Synthesize the crime-thriller tension kit (our own sounds: licence 'own', bake anywhere, no credit needed).

    python synth_sfx.py        # writes assets/audio/sfx-synth/*.wav (48 kHz stereo, peak -1 dBFS) + registers them

Deterministic (fixed seeds), so forks regenerate identical files. Each sound: name -> (function, mood, use).
"""
import json, os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', 'assets', 'audio')
OUT = os.path.join(ROOT, 'sfx-synth')
R = np.random.default_rng(7)


def t_(d):
    return np.arange(int(d * SR)) / SR


def lp(x, f, o=4):
    return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)


def hp(x, f, o=4):
    return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)


def bp(x, lo, hi, o=2):
    return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)


def sweep(f0, f1, d, curve=2.0):
    t = t_(d)
    f = f0 + (f1 - f0) * (t / d) ** curve
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def saw(f, d, det=0.0):
    t = t_(d)
    return 2 * ((t * f * (1 + det)) % 1) - 1


def env(n, a, r, shape=1.0):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na) ** shape
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** shape
    return e


def verb(x, tail=2.2, mix=.35, seed=1):
    rng = np.random.default_rng(seed)
    ir = rng.normal(0, 1, int(tail * SR)) * np.exp(-np.linspace(0, 7, int(tail * SR)))
    ir = lp(ir, 5000)
    w = fftconvolve(x, ir)[:len(x) + int(tail * SR) // 2]
    w /= np.max(np.abs(w)) + 1e-9
    y = np.zeros(len(w)); y[:len(x)] = x
    return (1 - mix) * y / (np.max(np.abs(y)) + 1e-9) + mix * w


def stereo(x, width=.25, seed=2):
    d = int(.012 * SR)
    l = x
    r = np.concatenate([np.zeros(d), x[:-d]]) * (1 - width) + x * width
    return np.stack([l, r], 1)


# ---------------------------------------------------------------------------------- sounds
def riser():
    d = 4.0
    n = R.normal(0, 1, int(d * SR))
    t = t_(d)
    # moving band-pass: process in blocks, centre rising 200 -> 6000 Hz
    out = np.zeros_like(n); blk = 2400
    for i in range(0, len(n), blk):
        u = i / len(n)
        c = 200 * (30 ** u)
        out[i:i + blk] = bp(n[max(0, i - blk):i + blk], c * .7, min(c * 1.4, 20000))[-len(n[i:i + blk]):]
    tone = sweep(60, 900, d, 2.5) * .5 + sweep(61.5, 905, d, 2.5) * .5
    x = (out * .6 + tone * .5) * (t / d) ** 2.2
    return verb(x, 1.2, .2)


def hit_boom():
    d = 3.0
    t = t_(d)
    sub = np.sin(2 * np.pi * np.cumsum(30 + 45 * np.exp(-t * 6)) / SR) * np.exp(-t * 1.6)
    crack = lp(R.normal(0, 1, len(t)), 2500) * np.exp(-t * 18)
    return verb(sub * 1.0 + crack * .5, 2.5, .3)


def braam():
    d = 3.2
    x = sum(saw(f, d, dt) for f in (55, 82.41, 110) for dt in (-.004, 0, .005))
    t = t_(d)
    cut = 200 + 1800 * np.exp(-t * 1.2)
    y = np.zeros_like(x); blk = 1200
    for i in range(0, len(x), blk):
        y[i:i + blk] = lp(x[max(0, i - blk):i + blk], cut[i])[-len(x[i:i + blk]):]
    return verb(y * env(len(y), .04, 1.2), 2.0, .3)


def heartbeat(bpm, beats):
    gap = 60 / bpm
    d = gap * beats + .4
    x = np.zeros(int(d * SR))
    for k in range(beats):
        for off, amp in ((0, 1.0), (.24, .7)):   # lub-dub
            s = int((k * gap + off) * SR)
            tt = t_(.18)
            th = np.sin(2 * np.pi * (48 + 20 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 22) * amp
            x[s:s + len(th)] += th
    return lp(x, 160)


def clock_tick(secs=10):
    x = np.zeros(int((secs + .3) * SR))
    for k in range(secs * 2):          # tick-tock every 0.5 s
        s = int(k * .5 * SR)
        tt = t_(.05)
        f = 3200 if k % 2 == 0 else 2600
        c = (np.sin(2 * np.pi * f * tt) * .6 + R.normal(0, .5, len(tt))) * np.exp(-tt * 140)
        x[s:s + len(c)] += hp(c, 900)
    return verb(x, .6, .12)


def reverse_swell():
    h = hit_boom()[:int(2.2 * SR)]
    return h[::-1] * env(len(h), 0, .03)


def tension_strings():
    d = 12.0
    t = t_(d)
    notes = (110, 116.54, 164.81, 233.08)   # A, Bb, E, Bb' : minor-second cluster
    x = sum(saw(f, d, dt) * (1 + .3 * np.sin(2 * np.pi * (5.2 + i * .3) * t)) for i, f in enumerate(notes) for dt in (-.003, .004))
    x = lp(hp(x, 90), 1400)
    trem = .75 + .25 * np.sin(2 * np.pi * 7.5 * t)
    return verb(x * trem * env(len(x), 2.5, 2.5), 2.5, .35)


def pulse_drone(bpm=70, d=16.0):
    t = t_(d)
    drone = np.sin(2 * np.pi * 41.2 * t) + .5 * np.sin(2 * np.pi * 61.7 * t) + .25 * np.sin(2 * np.pi * 82.4 * t)
    ph = (t * bpm / 60) % 1
    pump = 1 - .7 * np.exp(-ph * 9)                 # sidechain-style throb on every beat
    kick = np.sin(2 * np.pi * (45 + 60 * np.exp(-ph * 40)) * ph) * np.exp(-ph * 12) * .8
    return lp(drone * pump * .6 + kick, 400) * env(len(t), 1.5, 1.5)


def dark_whoosh():
    d = 1.6
    n = R.normal(0, 1, int(d * SR))
    t = t_(d)
    out = np.zeros_like(n); blk = 1200
    for i in range(0, len(n), blk):
        u = i / len(n)
        c = 300 + 2500 * np.sin(np.pi * u)
        out[i:i + blk] = bp(n[max(0, i - blk):i + blk], c * .6, c * 1.5)[-len(n[i:i + blk]):]
    return out * np.sin(np.pi * t / d) ** 2


def sub_drop():
    d = 1.8
    t = t_(d)
    return np.sin(2 * np.pi * np.cumsum(30 + 90 * np.exp(-t * 3)) / SR) * env(len(t), .01, .6)


def cylinder_click():
    d = .35
    t = t_(d)
    click = hp(R.normal(0, 1, len(t)), 2500) * np.exp(-t * 260)
    ring = sum(np.sin(2 * np.pi * f * t) for f in (2950, 4410, 6120)) / 3 * np.exp(-t * 30) * .35
    thunk = np.sin(2 * np.pi * 180 * t) * np.exp(-t * 60) * .5
    return verb(click + ring + thunk, .4, .15)


def hammer_cock():
    a = cylinder_click()
    gap = np.zeros(int(.09 * SR))
    b = cylinder_click()[:int(.3 * SR)] * .8
    return np.concatenate([a[:int(.12 * SR)], gap, b])


def tape_stop():
    d = 1.2
    t = t_(d)
    f = 220 * (1 - t / d) ** 2 + 20
    x = saw(1, d) * 0
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) + .5 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
    return lp(x, 1200) * env(len(t), .01, .2)


def static_tension():
    d = 10.0
    n = hp(R.normal(0, 1, int(d * SR)), 3000) * .15
    crack = np.zeros_like(n)
    for k in range(60):
        s = int(R.uniform(0, d - .05) * SR)
        crack[s:s + 200] += R.normal(0, 1, 200) * np.exp(-np.arange(200) / 30)
    return (n + hp(crack, 1500) * .6) * env(len(n), 1, 1)


# ---- smoky club: tenor sax lick + upright bass + brushes (Six Chambers P2 "The Blue Orchid")
LICK = [(57, .32), (60, .28), (62, .22), (63, .14), (64, .62), (62, .24), (60, .26), (57, .9),   # A3 C4 D4 Eb4~E4 D4 C4 A3
        (55, .3), (57, .28), (60, .34), (64, .5), (63, .18), (62, .28), (60, .3), (57, 1.4)]


def _hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def tenor_sax(notes=LICK, glide=.045):
    """additive tenor sax: reedy harmonics with a ~1.2 kHz formant, breath noise, delayed vibrato, legato glides."""
    d = sum(n for _, n in notes) + .3
    tt = t_(d)
    f = np.zeros(len(tt)); a = np.zeros(len(tt)); vib = np.zeros(len(tt))
    pos = 0.0
    prev = _hz(notes[0][0])
    for m, nd in notes:
        s, e = int(pos * SR), int((pos + nd) * SR)
        hz = _hz(m)
        k = np.arange(e - s) / SR
        g = np.clip(k / glide, 0, 1)
        f[s:e] = prev + (hz - prev) * (g * g * (3 - 2 * g))
        a[s:e] = np.clip(k / .035, 0, 1) * (1 - .25 * np.clip((k - nd + .08) / .08, 0, 1)) * (.85 + .15 * (m % 3 == 0))
        vib[s:e] = np.clip((k - .22) / .2, 0, 1)
        prev = hz
        pos += nd
    a[int(pos * SR):] = 0
    f[f == 0] = prev
    f = f * (1 + .006 * vib * np.sin(2 * np.pi * 5.2 * tt))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.zeros(len(tt))
    for h in range(1, 24):
        fh = f * h
        form = np.exp(-((fh - 1200) / 900) ** 2) * 1.6 + np.exp(-((fh - 2600) / 700) ** 2) * .6 + 1 / h ** .8
        x += np.where(fh < 9000, form, 0) * np.sin(h * ph + .3 * h) * (.75 if h % 2 == 0 else 1.0)
    x = np.tanh(1.6 * x / (np.max(np.abs(x)) + 1e-9))                       # reed bite
    breath = bp(R.normal(0, 1, len(tt)), 900, 4200) * .12 * (1 + 2 * np.abs(np.gradient(a)) * SR / 40)
    a = lp(a, 30)
    return (x + breath) * a


def upright_bass(d, bpm=92, notes=(33, 36, 40, 43, 45, 43, 40, 36, 33, 35, 36, 40)):
    out = np.zeros(int(d * SR)); step = 60 / bpm
    for i in range(int(d / step)):
        m = notes[i % len(notes)]; s = int(i * step * SR)
        k = t_(min(step * 1.1, d - i * step))
        p = (np.sin(2 * np.pi * _hz(m) * k) + .5 * np.sin(4 * np.pi * _hz(m) * k) + .2 * np.sin(6 * np.pi * _hz(m) * k)) * np.exp(-k * 4.5)
        p[:120] *= np.linspace(0, 1, 120)
        out[s:s + len(p)] += p[:len(out) - s]
    return lp(out, 900)


def brushes(d, bpm=92):
    out = np.zeros(int(d * SR)); step = 60 / bpm
    for i in range(int(d / step) * 2):
        s = int(i * step / 2 * SR); n = int((.22 if i % 2 == 0 else .1) * SR)
        sw = bp(R.normal(0, 1, n), 2500, 9000) * np.sin(np.linspace(0, np.pi, n)) * (.5 if i % 2 == 0 else .25)
        out[s:s + n] += sw[:len(out) - s]
    return out


def tape_warp(x, stop_s, ramp=.38):
    """tape stop baked in: playback rate eases 1 -> 0 over `ramp` s ending at stop_s, then silence."""
    s0 = int((stop_s - ramp) * SR)
    rate = np.ones(int(stop_s * SR))
    r = np.linspace(1, 0, len(rate) - s0) ** 1.6
    rate[s0:] = r
    pos = np.cumsum(rate) - 1
    y = np.interp(pos, np.arange(len(x)), x)
    y[-int(.04 * SR):] *= np.linspace(1, 0, int(.04 * SR))
    return y


def club_combo(stop=None):
    sax = tenor_sax()
    d = len(sax) / SR
    mixd = verb(sax * .9, tail=1.6, mix=.22, seed=4)
    n = len(mixd)
    bed = np.zeros(n)
    b = upright_bass(d) * .28; br = brushes(d) * .16
    bed[:len(b)] += b; bed[:len(br)] += br
    x = mixd / (np.max(np.abs(mixd)) + 1e-9) + bed
    x = lp(x, 7000) * env(n, .02, .6)
    if stop:
        x = tape_warp(x, stop)
    return x


SOUNDS = {
    'riser-4s': (riser, 'rising dread, noise + pitch sweep', 'into a reveal; end on the cut'),
    'hit-boom': (hit_boom, 'cinematic impact, sub + crack + tail', 'the twist word ("me", "five")'),
    'braam': (braam, 'trailer brass blast, A minor', 'hard reveal, title card'),
    'heartbeat-60': (lambda: heartbeat(60, 8), 'slow heartbeat, 8 beats', 'under confession / lost night'),
    'heartbeat-100': (lambda: heartbeat(100, 12), 'racing heartbeat, 12 beats', 'panic, discovery'),
    'clock-tick-10s': (clock_tick, 'tick-tock 10 s', 'waiting, countdown, 2 a.m.'),
    'reverse-swell': (reverse_swell, 'reversed boom swelling in', '0.5-2 s before a hit'),
    'tension-strings-12s': (tension_strings, 'minor-second string cluster with tremolo', 'bed under the scariest lines'),
    'pulse-drone-70bpm': (pulse_drone, 'throbbing sub drone, 70 bpm', 'modern true-crime bed under the voice'),
    'pulse-bed-34s': (lambda: pulse_drone(70, 34.0), 'throbbing sub drone bed, 70 bpm, 34 s (no loop seam)', 'music bed for a 30 s part'),
    'dark-whoosh': (dark_whoosh, 'filtered whoosh', 'panel transitions'),
    'sub-drop': (sub_drop, 'sub drop', 'scene cut to black'),
    'cylinder-click': (cylinder_click, 'revolver cylinder click', 'each chamber turn'),
    'hammer-cock': (hammer_cock, 'hammer cocked (double click)', 'gun raised, end card'),
    'tape-stop': (tape_stop, 'tape stop / power down', 'freeze frame, memory gap'),
    'static-tension-10s': (static_tension, 'crackle + hiss', 'old film, flashback, surveillance'),
    'club-sax-7s': (club_combo, 'smoky club combo: tenor sax lick, upright bass, brushes (A minor blues)', 'a jazz club, a singer, flashback to a night out'),
    'club-sax-stop': (lambda: club_combo(1.45), 'the club combo cut dead by a tape stop at 1.45 s', 'the music stops mid-song (cold open)'),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    reg = []
    for name, (fn, mood, use) in SOUNDS.items():
        x = np.asarray(fn(), np.float64)
        x = stereo(x) if x.ndim == 1 else x
        x = x / (np.max(np.abs(x)) + 1e-9) * 10 ** (-1 / 20)
        p = os.path.join(OUT, name + '.wav')
        wavfile.write(p, SR, (x * 32767).astype(np.int16))
        reg.append({'id': name, 'file': f'sfx-synth/{name}.wav', 'license': 'own', 'usage': 'bake', 'credit_line': None,
                    'mood': mood, 'use_for': use, 'duration_s': round(len(x) / SR, 2)})
        print(f'  {name:<22} {len(x) / SR:5.1f}s  {mood}')
    lib = json.load(open(os.path.join(ROOT, 'library.json'), encoding='utf-8'))
    lib['sfx_synth'] = reg
    json.dump(lib, open(os.path.join(ROOT, 'library.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
