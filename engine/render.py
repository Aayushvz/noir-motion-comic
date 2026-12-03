"""Render a noir project.

    python render.py <project_dir> --stills 0.4,12.5,30       # full-size QA stills -> <proj>/review/
    python render.py <project_dir> --sheet                     # contact sheet of every shot (mid frame)
    python render.py <project_dir>                             # full render: clip per shot -> concat -> mux

Project layout: story.py (ACCENT, EMPH, DISPLAY, TTS_TEXT, build(tl) -> list[Shot]), data/words.json,
audio/mix.wav (optional; falls back to audio/voice.mp3). Shots are keyed to word timestamps via Timeline.
"""
import importlib.util, json, math, os, re, subprocess, sys, time
from dataclasses import dataclass, field
from multiprocessing import Pool
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noir as N  # noqa: E402


@dataclass
class Shot:
    name: str
    start: float
    end: float
    draw: object                      # draw(page, t_global, dur)
    trans: str = 'cut'                # transition INTO this shot: cut | whip | tear | shatter | ink
    trans_dur: float = 0.27
    impacts: list = field(default_factory=list)   # [(t, dict(punch, shake, flash))]
    sfx: list = field(default_factory=list)       # [(t, text, x, y, angle, color, size)]
    boxes: list = field(default_factory=list)     # [(t0, t1, text, x, y)]
    caption_y: float = None


def _norm(s):
    return re.sub(r"[^a-z0-9']", '', s.lower())


class Timeline:
    def __init__(self, words):
        self.words = words
        self.keys = [_norm(w.get('spoken', w['text'])) for w in words]

    def _find(self, phrase, occ=1):
        toks = [_norm(x) for x in phrase.split()]
        hit = 0
        for i in range(len(self.keys) - len(toks) + 1):
            if self.keys[i:i + len(toks)] == toks:
                hit += 1
                if hit == occ:
                    return i, i + len(toks) - 1
        raise KeyError(f'phrase not in words: {phrase!r} (occurrence {occ})')

    def at(self, phrase, occ=1):
        return self.words[self._find(phrase, occ)[0]]['start']

    def end(self, phrase, occ=1):
        return self.words[self._find(phrase, occ)[1]]['end']

    @property
    def total(self):
        return self.words[-1]['end']


PAUSE = '[pause]'


def display_word(tok, display):
    """spoken token -> caption text (e.g. 'four-oh-nine.' -> '409.'), keeps trailing punctuation."""
    core = _norm(tok)
    if display and core in display:
        tail = re.search(r'[.,!?:;"”]*$', tok).group(0)
        head = re.match(r'^["“]*', tok).group(0)
        return head + display[core] + tail
    return tok


def spoken_tokens(text):
    return [x for x in text.split() if x != PAUSE]


def estimate_words(text, display=None, wps=2.45):
    """PREVIEW ONLY timing (no audio yet). Real builds must use forced/API timestamps."""
    out, t = [], 0.35
    for tok in text.split():
        if tok == PAUSE:
            t += .55
            continue
        spoken = tok
        dur = max(.16, len(re.sub(r'\W', '', tok)) * .062 + .08)
        out.append({'text': display_word(tok, display), 'spoken': spoken, 'start': round(t, 3), 'end': round(t + dur, 3)})
        t += dur + .06
        if tok[-1] in '.?!':
            t += .42
        elif tok[-1] in ',:;':
            t += .2
    return out


def load_project(proj):
    spec = importlib.util.spec_from_file_location('story', os.path.join(proj, 'story.py'))
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, proj)
    spec.loader.exec_module(m)
    wpath = os.path.join(proj, 'data', 'words.json')
    est = False
    if os.path.exists(wpath):
        words = json.load(open(wpath, encoding='utf-8'))
    else:
        words = estimate_words(m.TTS_TEXT, m.DISPLAY)
        est = True
    tl = Timeline(words)
    shots = m.build(tl)
    for i in range(len(shots) - 1):  # shots tile the timeline
        shots[i].end = shots[i + 1].start
    shots[-1].end = max(shots[-1].end, tl.total + 1.0)
    groups = N.group_words(words)
    return m, words, tl, shots, groups, est


def shot_at(shots, t):
    for i, s in enumerate(shots):
        if s.start <= t < s.end:
            return i
    return len(shots) - 1


def render_shot_frame(m, s, t, fi):
    page = N.Page(t)
    s.draw(page, t, s.end - s.start)   # global time: shots key off absolute word times
    img = N.compose(page, m.ACCENT, fi, seed=hash(s.name) % 1000)
    for ti, kw in s.impacts:
        img = N.impact_fx(img, t - ti, seed=int(ti * 100), **kw)
    return img


def frame(m, shots, groups, t, fi):
    i = shot_at(shots, t)
    s = shots[i]
    img = render_shot_frame(m, s, t, fi)
    if i > 0 and s.trans != 'cut' and t - s.start < s.trans_dur:
        u = (t - s.start) / s.trans_dur
        prev = render_shot_frame(m, shots[i - 1], t, fi)
        img = N.whip(prev, img, u) if s.trans == 'whip' else N.reveal(prev, img, u, s.trans, seed=i)
    for sh in (shots[i - 1:i + 1] if i > 0 else [s]):
        for (ts, text, x, y, ang, col, size) in sh.sfx:
            img = N.sfx(img, text, x, y, t - ts, size, ang, col, m.ACCENT)
        for (t0, t1, text, x, y) in sh.boxes:
            if t0 <= t < t1:
                img = N.caption_box(img, text, x, y)
    img = N.subtitles(img, groups, t, m.ACCENT, getattr(m, 'EMPH', ()), s.caption_y)
    return img


# ------------------------------------------------------------------------------------------- workers
_G = {}


def _init(proj):
    _G['proj'] = proj
    _G['m'], _G['words'], _G['tl'], _G['shots'], _G['groups'], _ = load_project(proj)


def _render_clip(i):
    m, shots, groups, proj = _G['m'], _G['shots'], _G['groups'], _G['proj']
    s = shots[i]
    f0, f1 = int(round(s.start * N.FPS)), int(round(s.end * N.FPS))
    if i == 0:
        f0 = 0
    out = os.path.join(proj, 'renders', 'clips', f'{i:03d}.mp4')
    tmp = out + '.tmp.mp4'
    src_t = max(os.path.getmtime(os.path.join(proj, f)) for f in ('story.py', 'data/words.json') if os.path.exists(os.path.join(proj, f)))
    only = os.environ.get('NOIR_ONLY')   # e.g. "0,1,2": re-render just these shots, reuse every other clip as is
    if only and os.path.exists(out) and str(i) not in only.split(','):
        return i, f1 - f0
    if not only and os.path.exists(out) and os.path.getmtime(out) > src_t and os.environ.get('NOIR_FRESH') != '1':
        return i, f1 - f0          # resume: clip already rendered from the current story + timing
    enc = N.BIBLE['encode']
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{N.W}x{N.H}', '-r', str(N.FPS),
           '-i', '-', '-c:v', 'libx264', '-preset', enc['preset'], '-crf', str(enc['crf']), '-maxrate', enc['maxrate'], '-bufsize', enc['bufsize'], '-pix_fmt', 'yuv420p',
           '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        img = frame(m, shots, groups, fi / N.FPS, fi)
        p.stdin.write(img.tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)
        return i, f1 - f0
    raise RuntimeError(f'ffmpeg failed on clip {i}')


def render_all(proj, procs=8):
    m, words, tl, shots, groups, est = load_project(proj)
    os.makedirs(os.path.join(proj, 'renders', 'clips'), exist_ok=True)
    t0 = time.time()
    order = sorted(range(len(shots)), key=lambda i: -(shots[i].end - shots[i].start))
    with Pool(procs, _init, (proj,)) as pool:
        for i, n in pool.imap_unordered(_render_clip, order):
            print(f'  clip {i:02d} {shots[i].name:<14} {n:4d} frames  ({time.time() - t0:5.0f}s)', flush=True)
    lst = os.path.join(proj, 'renders', 'clips', 'list.txt')
    with open(lst, 'w') as fh:
        for i in range(len(shots)):
            fh.write(f"file '{i:03d}.mp4'\n")
    silent = os.path.join(proj, 'renders', 'silent.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-bsf:v', 'h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0', silent], check=True)
    audio = next((os.path.join(proj, 'audio', a) for a in ('mix.wav', 'voice.mp3') if os.path.exists(os.path.join(proj, 'audio', a))), None)
    final = os.path.join(proj, 'renders', 'final.mp4')
    if audio:
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                        '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest', '-movflags', '+faststart', final], check=True)
    else:
        os.replace(silent, final)
    N.srt(groups, os.path.join(proj, 'renders', 'final.srt'))
    print('done', final, f'{time.time() - t0:.0f}s', '(ESTIMATED TIMING - preview only)' if est else '')
    return final


def stills(proj, times, tag='still'):
    m, words, tl, shots, groups, est = load_project(proj)
    os.makedirs(os.path.join(proj, 'review'), exist_ok=True)
    paths = []
    for t in times:
        fi = int(round(t * N.FPS))
        img = frame(m, shots, groups, fi / N.FPS, fi)
        p = os.path.join(proj, 'review', f'{tag}_{t:06.2f}.png')
        img.save(p)
        paths.append(p)
    return paths


def sheet(proj, cols=5, frac=.6):
    m, words, tl, shots, groups, est = load_project(proj)
    thumbs = []
    for i, s in enumerate(shots):
        t = s.start + (s.end - s.start) * frac
        fi = int(round(t * N.FPS))
        thumbs.append(frame(m, shots, groups, fi / N.FPS, fi).resize((270, 480), Image.LANCZOS))
    rows = math.ceil(len(thumbs) / cols)
    out = Image.new('RGB', (cols * 280 + 10, rows * 490 + 10), (30, 30, 30))
    for i, th in enumerate(thumbs):
        out.paste(th, (10 + (i % cols) * 280, 10 + (i // cols) * 490))
    os.makedirs(os.path.join(proj, 'review'), exist_ok=True)
    p = os.path.join(proj, 'review', 'sheet.png')
    out.save(p)
    print(p, '(estimated timing)' if est else '')
    return p


if __name__ == '__main__':
    proj = os.path.abspath(sys.argv[1])
    if '--stills' in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index('--stills') + 1].split(',')]
        print('\n'.join(stills(proj, ts)))
    elif '--sheet' in sys.argv:
        sheet(proj)
    else:
        render_all(proj, int(os.environ.get('NOIR_PROCS', 8)))
