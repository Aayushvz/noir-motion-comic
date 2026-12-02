"""ElevenLabs voiceover with word timestamps.

    python tts.py <project> --voice <voice_id> [--model eleven_multilingual_v2] [--stability .45] [--speed 1.0]
    python tts.py <project> --import <audio.mp3> <timestamps.json>     # user-supplied audio + ElevenLabs JSON

Reads the API key ONLY from the ELEVENLABS_API_KEY environment variable. The key is never printed, logged or saved.
Writes audio/voice.mp3, data/alignment_raw.json (character timings) and data/words.json (word timings + caption text).
"""
import base64, json, os, re, sys, urllib.request, urllib.error

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
from render import PAUSE, display_word, spoken_tokens, _norm  # noqa: E402
import importlib.util  # noqa: E402

API = 'https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128'


def load_story(proj):
    spec = importlib.util.spec_from_file_location('story', os.path.join(proj, 'story.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def tts_text(text, pause_s=0.6):
    return text.replace(PAUSE, f'<break time="{pause_s}s" />')


def words_from_alignment(al, text, display):
    """group character timings into words, drop SSML tag tokens, map onto the script's spoken tokens."""
    chars = al['characters']
    st, en = al['character_start_times_seconds'], al['character_end_times_seconds']
    raw, cur = [], None
    for c, a, b in zip(chars, st, en):
        if c.isspace():
            if cur:
                raw.append(cur); cur = None
            continue
        if cur is None:
            cur = {'s': '', 'start': a, 'end': b}
        cur['s'] += c
        cur['end'] = b
    if cur:
        raw.append(cur)
    raw = [w for w in raw if not (w['s'].startswith('<') or w['s'].startswith('time=') or w['s'] in ('/>',) or _norm(w['s']) == '')]
    toks = spoken_tokens(text)
    out, j = [], 0
    for tok in toks:
        if j >= len(raw):
            raise SystemExit(f'alignment ran out of words at {tok!r}')
        # tolerate split/merged tokens: merge raw words until normalized text matches
        acc, k = raw[j]['s'], j
        while _norm(acc) != _norm(tok) and k + 1 < len(raw) and len(_norm(acc)) < len(_norm(tok)):
            k += 1
            acc += raw[k]['s']
        if _norm(acc) != _norm(tok):
            print(f'  warn: token {tok!r} matched audio {acc!r}')
        out.append({'text': display_word(tok, display), 'spoken': tok, 'start': round(raw[j]['start'], 3), 'end': round(raw[k]['end'], 3)})
        j = k + 1
    return out


def main():
    proj = os.path.abspath(sys.argv[1])
    args = sys.argv[2:]
    m = load_story(proj)
    os.makedirs(os.path.join(proj, 'audio'), exist_ok=True)
    os.makedirs(os.path.join(proj, 'data'), exist_ok=True)
    if '--import' in args:
        i = args.index('--import')
        audio, js = args[i + 1], args[i + 2]
        data = json.load(open(js, encoding='utf-8'))
        al = data.get('alignment') or data.get('normalized_alignment') or data
        with open(audio, 'rb') as src, open(os.path.join(proj, 'audio', 'voice.mp3'), 'wb') as dst:
            dst.write(src.read())
    else:
        key = os.environ.get('ELEVENLABS_API_KEY')
        if not key:
            raise SystemExit('ELEVENLABS_API_KEY is not set in this environment (set it, restart the app, retry).')
        vid = args[args.index('--voice') + 1]
        model = args[args.index('--model') + 1] if '--model' in args else 'eleven_multilingual_v2'
        stab = float(args[args.index('--stability') + 1]) if '--stability' in args else .45
        speed = float(args[args.index('--speed') + 1]) if '--speed' in args else 1.0
        body = {'text': tts_text(m.TTS_TEXT), 'model_id': model,
                'voice_settings': {'stability': stab, 'similarity_boost': .8, 'style': .3, 'use_speaker_boost': True, 'speed': speed}}
        req = urllib.request.Request(API.format(vid=vid), json.dumps(body).encode(), method='POST',
                                     headers={'xi-api-key': key, 'Content-Type': 'application/json', 'Accept': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read())
        except urllib.error.HTTPError as e:  # report status + message, never headers
            raise SystemExit(f'ElevenLabs HTTP {e.code}: {e.read()[:400].decode(errors="replace")}')
        with open(os.path.join(proj, 'audio', 'voice.mp3'), 'wb') as fh:
            fh.write(base64.b64decode(data['audio_base64']))
        al = data.get('alignment') or data.get('normalized_alignment')
        json.dump({'voice_id': vid, 'model': model, 'voice_settings': body['voice_settings']},
                  open(os.path.join(proj, 'audio', 'voice.json'), 'w'), indent=1)
    json.dump(al, open(os.path.join(proj, 'data', 'alignment_raw.json'), 'w', encoding='utf-8'))
    words = words_from_alignment(al, m.TTS_TEXT, m.DISPLAY)
    json.dump(words, open(os.path.join(proj, 'data', 'words.json'), 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
    print(f'voice ok: {len(words)} words, {words[-1]["end"]:.2f}s')


if __name__ == '__main__':
    main()
