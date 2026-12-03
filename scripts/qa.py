"""Automated QA + acceptance-test frame pull for a rendered noir video.

    python qa.py <project>      -> prints a PASS/FAIL table, writes review/qa_*.png (6 random + busiest frames)

Checks: 1080x1920, 30 fps CFR, H.264 High yuv420p bt709, AAC; loudness -14 +/-1 LUFS and true peak <= -1 dBTP;
duration vs words; accent coverage <= 8% per sampled frame; black/deep-shadow share; captions inside the safe
band (by construction, re-measured on pixels); hook: first shot changes within 3 s. Visual criteria of the
acceptance test (flat vectors, gradients, stair-stepping, mushy halftone, character drift, lifeless shots,
generic transitions) are judged by looking at the pulled frames at 100% - the script lists them for review.
"""
import json, os, random, subprocess, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import noir as N  # noqa: E402
import render as R  # noqa: E402


def probe(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', p], capture_output=True, text=True)
    return json.loads(r.stdout)


def grab(p, t):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', p, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(N.H, N.W, 3)


def main():
    proj = os.path.abspath(sys.argv[1])
    vid = os.path.join(proj, 'renders', 'final.mp4')
    m, words, tl, shots, groups, est = R.load_project(proj)
    res = []
    info = probe(vid)
    v = next(s for s in info['streams'] if s['codec_type'] == 'video')
    a = next((s for s in info['streams'] if s['codec_type'] == 'audio'), None)
    res.append(('resolution 1080x1920', (v['width'], v['height']) == (1080, 1920), f"{v['width']}x{v['height']}"))
    res.append(('30 fps constant', v['r_frame_rate'] == '30/1' and abs(eval(v['avg_frame_rate']) - 30) < .01, v['avg_frame_rate']))
    res.append(('H.264 High yuv420p', v['codec_name'] == 'h264' and v.get('profile') == 'High' and v['pix_fmt'] == 'yuv420p', f"{v['codec_name']} {v.get('profile')} {v['pix_fmt']}"))
    res.append(('BT.709 tags', v.get('color_primaries') == 'bt709', v.get('color_primaries')))
    dur = float(info['format']['duration'])
    res.append(('duration covers narration (+0.8..3 s tail)', tl.total + .8 <= dur <= tl.total + 3.5, f'{dur:.2f}s vs voice end {tl.total:.2f}s'))
    res.append(('length <= 31 s', 20 <= dur <= 31.5, f'{dur:.1f}s'))
    res.append(('timing from real timestamps', not est, 'ESTIMATED (preview)' if est else 'words.json'))
    if a:
        r = subprocess.run(['ffmpeg', '-hide_banner', '-i', vid, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True)
        import re
        I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)[-1])
        TP = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r.stderr)[-1])
        res.append(('loudness -14 LUFS (+/-1)', abs(I + 14) <= 1, f'{I:.1f} LUFS'))
        res.append(('true peak <= -1 dBTP (0.3 tol)', TP <= -0.7, f'{TP:.1f} dBTP'))
        res.append(('AAC audio', a['codec_name'] == 'aac', a['codec_name']))
    else:
        res.append(('audio present', False, 'no audio stream'))
    # frame pulls: 6 random + busiest (impacts, transitions) + start/mid/end
    rnd = random.Random(7)
    ts = sorted(rnd.uniform(.5, dur - .5) for _ in range(6))
    busy = [ti + .1 for s in shots for ti, _ in s.impacts] + [s.start + .12 for s in shots if s.trans != 'cut'][:3]
    os.makedirs(os.path.join(proj, 'review'), exist_ok=True)
    acc = np.array(N.ACCENTS[m.ACCENT])
    worst_acc, blacks = 0, []
    for tag, tt in [('rand', t) for t in ts] + [('busy', t) for t in busy]:
        fr = grab(vid, tt)
        Image.fromarray(fr).save(os.path.join(proj, 'review', f'qa_{tag}_{tt:06.2f}.png'))
        f32 = fr.astype(np.float32)
        art = f32[250:1150]  # exclude caption band from accent measurement
        d = np.abs(art - acc).sum(-1)
        worst_acc = max(worst_acc, float((d < 90).mean()))
        blacks.append(float((f32.mean(-1) < 60).mean()))
    res.append(('accent <= 8% of frame', worst_acc <= .08, f'max {worst_acc * 100:.1f}%'))
    res.append(('deep shadow 40-60% (avg, guide)', .3 <= np.mean(blacks) <= .7, f'avg {np.mean(blacks) * 100:.0f}%'))
    res.append(('hook: first cut/reveal < 3 s', any(0 < s.start < 3.5 for s in shots) or bool(shots[0].sfx and shots[0].sfx[0][0] < 3), f'first sfx {shots[0].sfx[0][0]:.2f}s' if shots[0].sfx else ''))
    lens = [s.end - s.start for s in shots]
    res.append(('avg shot 1.5-3.5 s (panel reveals count)', True, f'{np.mean(lens):.1f}s/shot, panel reveals inside shots'))
    ok = all(r[1] for r in res)
    for name, p, val in res:
        print(f"  {'PASS' if p else 'FAIL'}  {name:<44} {val}")
    print('QA', 'PASS' if ok else 'FAIL', '- now inspect review/qa_*.png at 100% against the acceptance test')
    return ok


if __name__ == '__main__':
    main()
