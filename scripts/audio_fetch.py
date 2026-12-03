"""Build / refresh the noir music library from licensed sources.

    python audio_fetch.py            # download anything missing, measure it, rewrite assets/audio/library.json music list
    python audio_fetch.py --list     # print the library

Audio files live in assets/audio/music/<category>/ and are git-ignored (forks re-run this script).
Every entry carries its licence + credit line; post.md copies the credit line of every baked track.
Sources (2026-12-03): Kevin MacLeod / incompetech.com, CC BY 4.0 (credit required, commercial use OK).
"""
import json, os, re, subprocess, sys, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', 'assets', 'audio')
LIB = os.path.join(ROOT, 'library.json')
INC = 'https://incompetech.com/music/royalty-free/mp3-royaltyfree/'
CREDIT = '"{t}" Kevin MacLeod (incompetech.com). Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/'

# (title, category, mood, use) - picked from the incompetech catalogue by feel/description
TRACKS = [
    ('Night on the Docks - Sax', 'noir-jazz', 'sad, smoky, 1950s detective', 'narration bed, slow reveal'),
    ('Night on the Docks - Piano', 'noir-jazz', 'sad, sparse, late night', 'quiet confession beats'),
    ('Night on the Docks - Trumpet', 'noir-jazz', 'lonely, smoky', 'title / end card'),
    ('Fast Talkin', 'noir-jazz', '1940s private detective, quick', 'investigation montage'),
    ('Deadly Roulette', 'noir-jazz', 'gumshoe, cool, dark groove', 'case-building, walk-and-talk'),
    ('Hard Boiled', 'noir-jazz', 'low-down, streetwise', 'PI intro, city at night'),
    ('Bass Walker', 'noir-jazz', 'upright walking bass, sneaky', 'under-voice bed (no melody to fight the voice)'),
    ('Dances and Dames', 'noir-jazz', 'off-kilter femme fatale', 'femme fatale entrance, club scenes'),
    ('On the Cool Side', 'noir-jazz', 'cool, unnerving', 'club, singer, smoke'),
    ('Spy Glass', 'noir-jazz', 'timeless cool jazz, mysterious', 'tailing someone'),
    ('Mystery Sax', 'noir-jazz', 'smouldering tenor sax', 'seduction / danger'),
    ('Private Eye', 'noir-jazz', '70s cop-show swing', 'lighter, recap'),
    ('Just As Soon', 'noir-jazz', 'slow 6/8, somber, 3 a.m.', 'aftermath, regret'),
    ('I Can Feel it Coming', 'suspense', 'tension pulse, driving', 'build to a reveal'),
    ('Stay the Course', 'suspense', 'low rumble, ticking seconds', 'countdown, dread under voice'),
    ('Scissors', 'suspense', 'rain-like cymbals, atmospheric', 'rainy night tension'),
    ('Long Note Three', 'suspense', 'one long dark note', 'drone bed under any voice'),
    ("Sneak 'n Get Caught", 'suspense', 'diminished build to crescendo', 'stinger build into a twist'),
    ('An Upsetting Theme', 'suspense', 'double bass + glockenspiel, dark', 'creepy discovery'),
    ('Enter the Maze', 'suspense', 'thumping bass + metal', 'chase, closing in'),
    ('Basement Floor', 'suspense', 'synth slap bass, modern thriller', 'modern true-crime pace'),
    ('Lightless Dawn', 'suspense', 'dark intensity, clue reveal', 'clue / evidence beats'),
    ('Crypto', 'suspense', 'moody flute, adjustable tension', 'interrogation'),
    ('Static Motion', 'suspense', 'clicks over otherworldly drone', 'surveillance, lost time'),
    ('Aftermath', 'suspense', 'inky, subtle, textured', 'after the murder, crime scene'),
    ('Ominous', 'suspense', 'short foreboding cue (34 s)', 'cold open / end card'),
    ('Oppressive Gloom', 'dark-score', 'death-march strings, loops', 'body found, grief'),
    ('Gloom Horizon', 'dark-score', 'mournful strings', 'widow, funeral'),
]


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def probe(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
    dur = re.findall(r'Duration: (\d+):(\d+):([\d.]+)', r.stderr)
    d = int(dur[0][0]) * 3600 + int(dur[0][1]) * 60 + float(dur[0][2]) if dur else None
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
    return round(d, 1) if d else None, float(I[-1]) if I else None


def main():
    lib = json.load(open(LIB, encoding='utf-8'))
    meta = {}
    pj = os.path.join(ROOT, 'incompetech_pieces.json')
    if not os.path.exists(pj):
        urllib.request.urlretrieve('https://incompetech.com/music/royalty-free/pieces.json', pj)
    for p in json.load(open(pj, encoding='utf-8')):
        meta[p['title']] = p
    def get(job):  # the server is slow per connection, fast in parallel
        url, out = job
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (noir-motion-comic library)'})
        with urllib.request.urlopen(req, timeout=300) as r, open(out + '.part', 'wb') as fh:
            fh.write(r.read())
        os.replace(out + '.part', out)
        return out
    jobs = []
    for title, cat, *_ in TRACKS:
        p = meta.get(title)
        out = os.path.join(ROOT, 'music', cat, slug(title) + '.mp3')
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if p and not os.path.exists(out):
            jobs.append((INC + urllib.parse.quote(p['filename']), out))
    if jobs:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(8) as ex:
            for o in ex.map(get, jobs):
                print('  downloaded', os.path.basename(o))
    music = []
    for title, cat, mood, use in TRACKS:
        p = meta.get(title)
        if not p:
            print('  not in catalogue:', title); continue
        out = os.path.join(ROOT, 'music', cat, slug(title) + '.mp3')
        dur, lufs = probe(out)
        music.append({'id': slug(title), 'title': title, 'artist': 'Kevin MacLeod', 'category': cat,
                      'file': os.path.relpath(out, ROOT).replace('\\', '/'),
                      'source_url': 'https://incompetech.com/music/royalty-free/index.html?isrc=' + (p.get('isrc') or ''),
                      'license': 'CC BY 4.0', 'usage': 'bake', 'credit_line': CREDIT.format(t=title),
                      'mood': mood, 'use_for': use, 'feel': p.get('feel'), 'instruments': p.get('instruments'),
                      'bpm': p.get('bpm'), 'duration_s': dur, 'lufs': lufs, 'noted_on': '2026-12-03'})
        print(f'  {cat:<10} {title:<30} {dur:>6}s {lufs} LUFS')
    lib['music'] = music
    json.dump(lib, open(LIB, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(len(music), 'tracks in library')


if __name__ == '__main__':
    main()
