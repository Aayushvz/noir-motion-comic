"""Audition page + sampler for the audio library.

    python audio_catalog.py     # writes assets/audio/index.html (players + credits) and assets/audio/sampler.mp3
                                  (12 s from the most characteristic part of every music track, with a spoken-free gap)
"""
import html, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', 'assets', 'audio')


def main():
    lib = json.load(open(os.path.join(ROOT, 'library.json'), encoding='utf-8'))
    rows = []
    sec = lambda title, items, cols: rows.append(f'<h2>{title}</h2>' + ''.join(cols(i) for i in items))
    def mus(m):
        return (f'<div class="t"><b>{html.escape(m["title"])}</b> <span>{m["category"]} · {m.get("bpm") or "-"} bpm · {m.get("duration_s")} s</span>'
                f'<p>{html.escape(m["mood"])} — <i>use for: {html.escape(m["use_for"])}</i></p>'
                f'<audio controls preload="none" src="{m["file"]}"></audio><small>{html.escape(m["credit_line"])}</small></div>')
    def sfx(s):
        return (f'<div class="t"><b>{s["id"]}</b> <span>{s["duration_s"]} s · own sound, no credit</span>'
                f'<p>{html.escape(s["mood"])} — <i>{html.escape(s["use_for"])}</i></p><audio controls preload="none" src="{s["file"]}"></audio></div>')
    def tr(x):
        return (f'<div class="t"><b>{html.escape(x["title"])}</b> <span>{html.escape(x.get("artist") or "")} · {x["trend_window"]} · add in-app</span>'
                f'<p>{html.escape(x.get("notes") or "")}</p><small><a href="{x["source_url"]}">{x["source_url"]}</a></small></div>')
    for cat in ('noir-jazz', 'suspense', 'dark-score'):
        sec(f'Music: {cat}', [m for m in lib.get('music', []) if m['category'] == cat], mus)
    sec('Thriller SFX kit (synthesized, ours)', lib.get('sfx_synth', []), sfx)
    sec('Trending sounds (platform only: pick in the Instagram / YouTube app)', lib.get('trending', []), tr)
    page = ('<!doctype html><meta charset="utf-8"><title>Noir audio library</title><style>body{background:#0A0A0C;color:#F1EDE4;'
            'font:15px system-ui;max-width:900px;margin:30px auto;padding:0 16px}h1{font-family:Impact;letter-spacing:1px}'
            'h2{color:#B3121B;border-bottom:1px solid #333;margin-top:34px}.t{padding:10px 0;border-bottom:1px solid #222}'
            'span{color:#999;margin-left:8px}p{margin:4px 0}small{color:#777;display:block}audio{width:100%;height:32px}a{color:#D9A21B}</style>'
            '<h1>NOIR AUDIO LIBRARY</h1><p>Music: Kevin MacLeod (incompetech.com), CC BY 4.0: copy the credit line into post.md when used. '
            'SFX kit: our own synthesis. Trending: never baked into the file; added in-app.</p>' + ''.join(rows))
    open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8').write(page)
    # sampler: 12 s per track starting at 30% (past the intro), 0.25 s fades, 0.6 s silence between
    parts, inputs = [], []
    ms = lib.get('music', [])
    for i, m in enumerate(ms):
        st = max(0.0, (m.get('duration_s') or 60) * .3)
        inputs += ['-ss', f'{st:.1f}', '-t', '12', '-i', os.path.join(ROOT, m['file'])]
        parts.append(f'[{i}:a]aresample=44100,aformat=channel_layouts=stereo,afade=t=in:d=0.25,afade=t=out:st=11.5:d=0.5,'
                     f'loudnorm=I=-16:TP=-1.5,aresample=44100,apad=pad_dur=0.6[a{i}]')
    fc = ';'.join(parts) + ';' + ''.join(f'[a{i}]' for i in range(len(ms))) + f'concat=n={len(ms)}:v=0:a=1[o]'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error'] + inputs + ['-filter_complex', fc, '-map', '[o]', '-b:a', '160k',
                    os.path.join(ROOT, 'sampler.mp3')], check=True)
    with open(os.path.join(ROOT, 'sampler.txt'), 'w', encoding='utf-8') as fh:
        for i, m in enumerate(ms):
            t = i * 12.6
            fh.write(f'{int(t // 60)}:{int(t % 60):02d}  {m["title"]}  ({m["category"]})\n')
    print('index.html + sampler.mp3 written')


if __name__ == '__main__':
    main()
