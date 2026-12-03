"""Sound mix keyed to the shot list: voice + synthesized rain bed + low noir drone + music bed (ducked)
+ a sound on every on-screen event (SFX lettering, transitions, impacts). Two-pass loudnorm to -14 LUFS / -1 dBTP.

    python mix.py <project> [--music <file>] [--no-music]
Writes audio/mix.wav. Sounds: synthesized (ring, rain, drone) + reel-core library one-shots.
"""
import json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'engine'))
import render as R  # noqa: E402

LIB = os.path.expanduser('~/.claude/skills/reel-core/library')
SFX = os.path.join(LIB, 'sfx')
DEFAULT_MUSIC = os.path.join(LIB, 'music', 'mystery-musicbox.m4a')


AUD = os.path.join(HERE, '..', 'assets', 'audio')


def lib(p):
    return os.path.join(SFX, p)


def own(name):
    """synthesized thriller kit (scripts/synth_sfx.py)"""
    return os.path.join(AUD, 'sfx-synth', name + '.wav')


def resolve_music(ref):
    """music id from assets/audio/library.json, or a file path."""
    lj = json.load(open(os.path.join(AUD, 'library.json'), encoding='utf-8'))
    for m in lj.get('music', []):
        if m['id'] == ref or (ref and os.path.exists(ref) and os.path.samefile(ref, os.path.join(AUD, m['file']))):
            return os.path.join(AUD, m['file']), m.get('lufs')
    return (ref, None) if ref and os.path.exists(ref) else (None, None)


# lettering text -> list of (source, gain dB). 'ring' = synthesized telephone bell.
SOUND_FOR = [
    (r'BR+ING', [('ring', -4)]),
    (r'CLICK', [(own('cylinder-click'), -2)]),
    (r'SHHK|SWISH', [(lib('story/page_2.wav'), -2), (own('dark-whoosh'), -10)]),
    (r'CLINK', [(own('cylinder-click'), -4), (lib('ui/ding_1.wav'), -16)]),
    (r'THUD|SLAM|THUMP', [(lib('impact/thump_2.wav'), 2), (lib('story/page_2.wav'), -8)]),
    (r'CLUNK|CLANK', [(lib('impact/thump_3.wav'), 0), (lib('history/bell_1.wav'), -14)]),
    (r'DING', [(lib('ui/ding_1.wav'), -2)]),
    (r'BANG', [(own('hit-boom'), -3), (lib('nature/thunder_1.wav'), -8)]),
    (r'CRACK|SNAP', [(lib('nature/thunder_1.wav'), -2)]),
    (r'RRIP|RIP', [(lib('story/page_3.wav'), 0), (lib('paper/tape_2.wav'), -6)]),
    (r'SKR|SCRA', [(lib('paper/tape_1.wav'), -4), (own('cylinder-click'), -14)]),
]
TRANS = {'whip': [(lib('motion/whoosh_1.wav'), -4)], 'tear': [(lib('story/page_3.wav'), 0), (lib('motion/swish_2.wav'), -6)],
         'shatter': [(lib('nature/thunder_2.wav'), -3), (lib('motion/whoosh_2.wav'), -6)], 'ink': [(lib('story/ink_1.wav'), -2)]}


def cues(proj):
    m, words, tl, shots, groups, est = R.load_project(proj)
    out = []
    # story-level stings: STINGERS = [(word phrase | seconds, sound id from the synth kit or a path, gain dB, offset s)]
    for st in getattr(m, 'STINGERS', ()):
        at, snd, g = st[:3]
        off = st[3] if len(st) > 3 else 0.0
        t = tl.at(at) if isinstance(at, str) else float(at)
        out.append((t + off, own(snd) if not os.path.exists(str(snd)) else snd, g))
    for s in shots:
        if s.trans in TRANS and s.start > 0:
            out += [(s.start - .04, src, g) for src, g in TRANS[s.trans]]
        for (ts, text, *_r) in s.sfx:
            for pat, srcs in SOUND_FOR:
                if re.search(pat, text):
                    out += [(ts, src, g) for src, g in srcs]
                    break
        for ti, kw in s.impacts:
            out.append((ti, lib('impact/thump_4.wav'), 3))
            if kw.get('flash') == 'white':
                out.append((ti, lib('nature/thunder_3.wav'), -2))
            if kw.get('flash') == 'black':
                out.append((ti, lib('nature/thunder_4.wav'), -5))
    return m, tl, out


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr[-2000:])
    return r


def main():
    proj = os.path.abspath(sys.argv[1])
    voice = os.path.join(proj, 'audio', 'voice.mp3')
    if not os.path.exists(voice):
        raise SystemExit('no audio/voice.mp3 yet (Gate 2 needs the voiceover first)')
    m, tl, cue = cues(proj)
    miss = sorted({c[1] for c in cue if c[1] != 'ring' and not os.path.exists(c[1])})
    if miss:
        print(f'  note: {len(miss)} sound files not found (library not installed?) - those cues are skipped')
    cue = [c for c in cue if c[1] == 'ring' or os.path.exists(c[1])]
    dur = tl.total + 2.2
    music = None if '--no-music' in sys.argv else (sys.argv[sys.argv.index('--music') + 1] if '--music' in sys.argv
                                                    else getattr(m, 'MUSIC', None) or DEFAULT_MUSIC)
    music, mlufs = resolve_music(music) if music else (None, None)
    # beds sit at about -32 LUFS before the final loudnorm (voice is ~-16): MUSIC_GAIN_DB nudges from there
    music_gain = round((-32 - mlufs) if mlufs is not None else -20, 1) + getattr(m, 'MUSIC_GAIN_DB', 0)
    music_start = getattr(m, 'MUSIC_START_S', 0.0)
    if music and not os.path.exists(music):
        print('  note: music bed not found, mixing without it'); music = None
    inputs = ['-i', voice,
              '-f', 'lavfi', '-t', f'{dur}', '-i', 'anoisesrc=color=pink:amplitude=0.6:seed=7',            # rain bed
              '-f', 'lavfi', '-t', f'{dur}', '-i', 'sine=f=55:sample_rate=48000',                          # drone A1
              '-f', 'lavfi', '-t', f'{dur}', '-i', 'sine=f=82.41:sample_rate=48000']                       # drone E2
    if music:
        inputs += ['-stream_loop', '-1', '-ss', f'{music_start}', '-t', f'{dur}', '-i', music]
    fc = ['[0:a]aresample=48000,aformat=channel_layouts=stereo,adelay=0|0,apad=whole_dur=%.2f[v]' % dur,
          '[v]asplit=2[vo][vsc]',
          '[1:a]highpass=f=500,lowpass=f=8000,tremolo=f=0.3:d=0.25,volume=-31dB,aformat=channel_layouts=stereo[rain]',
          '[2:a][3:a]amix=inputs=2,lowpass=f=300,tremolo=f=0.12:d=0.5,volume=-30dB,afade=t=in:d=2,aformat=channel_layouts=stereo[drone]']
    beds = ['[rain]', '[drone]']
    if music:
        fc.append(f'[4:a]aresample=48000,aformat=channel_layouts=stereo,volume={music_gain}dB,afade=t=in:d=1.5,afade=t=out:st={dur - 1.8:.2f}:d=1.8[mus0]')
        fc.append('[mus0][vsc]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=400[mus]')
        beds.append('[mus]')
    else:
        fc.append('[vsc]anullsink')
    idx = 4 + (1 if music else 0)
    labels = []
    for k, (t, src, g) in enumerate(cue):
        t = max(0.0, t)
        ms = int(t * 1000)
        if src == 'ring':  # classic bell: 2 detuned tones, 20 Hz strike modulation, 0.9 s bursts
            inputs += ['-f', 'lavfi', '-t', '0.95', '-i', 'aevalsrc=0.5*(sin(2*PI*1000*t)+sin(2*PI*1120*t))*(0.6+0.4*sin(2*PI*20*t))*exp(-0.6*t):s=48000']
            # a second ring burst 1.5 s later (matches the second BRRRING lettering)
        else:
            inputs += ['-i', src]
        fc.append(f'[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g}dB,adelay={ms}|{ms}[c{k}]')
        labels.append(f'[c{k}]')
        idx += 1
    allin = ['[vo]'] + beds + labels
    fc.append(''.join(allin) + f'amix=inputs={len(allin)}:normalize=0:duration=longest,atrim=0:{dur:.2f},alimiter=limit=0.5:attack=3:release=80:level=false[pre]')
    pre = os.path.join(proj, 'audio', 'premix.wav')
    run(['ffmpeg', '-y', '-loglevel', 'error'] + inputs + ['-filter_complex', ';'.join(fc), '-map', '[pre]', '-ar', '48000', pre])
    # two-pass loudnorm -> -14 LUFS, -1 dBTP
    r = run(['ffmpeg', '-hide_banner', '-i', pre, '-af', 'loudnorm=I=-14:TP=-1:LRA=11:print_format=json', '-f', 'null', '-'])
    js = json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}') + 1])
    af = (f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}"
          f":measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    out = os.path.join(proj, 'audio', 'mix.wav')
    mid = os.path.join(proj, 'audio', 'norm.wav')
    run(['ffmpeg', '-y', '-loglevel', 'error', '-i', pre, '-af', af, '-ar', '48000', mid])
    # final trim: measured gain to exactly -14 LUFS, true-peak limiter at -1 dBTP
    for _ in range(3):
        r = run(['ffmpeg', '-hide_banner', '-i', mid, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
        I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)[-1])
        if abs(I + 14) < .3:
            break
        tmp = mid + '.t.wav'
        run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mid, '-af',
             f'volume={-14 - I:.2f}dB,alimiter=limit=0.70:attack=1:release=50:level=false', '-ar', '48000', tmp])
        os.replace(tmp, mid)
    # always: sample-peak ceiling -2.5 dBFS so the AAC encode stays under -1 dBTP (AAC adds ~1 dB of overs)
    tmp = mid + '.l.wav'
    run(['ffmpeg', '-y', '-loglevel', 'error', '-i', mid, '-af', 'alimiter=limit=0.75:attack=1:release=60:level=false', '-ar', '48000', tmp])
    os.replace(tmp, mid)
    os.replace(mid, out)
    print(f'mix ok: {len(cue)} cues, {dur:.1f}s, {I:.1f} LUFS ->', out)


if __name__ == '__main__':
    main()
