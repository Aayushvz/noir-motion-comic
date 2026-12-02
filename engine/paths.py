"""Where stories live. Every story = one folder under NOIR_HOME (default: Desktop/Noir Animation)."""
import os, re


def desktop():
    for c in (os.path.join(os.environ.get('OneDrive', ''), 'Desktop'), os.path.expanduser('~/OneDrive/Desktop'), os.path.expanduser('~/Desktop')):
        if c and os.path.isdir(c):
            return c
    return os.path.expanduser('~')


NOIR_HOME = os.environ.get('NOIR_HOME') or os.path.join(desktop(), 'Noir Animation')


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:48]


def story_dir(series, part=1):
    """Noir Animation/<series-slug>/part-<n>/  (one folder per series, one sub-folder per part)"""
    return os.path.join(NOIR_HOME, slug(series), f'part-{part}')
