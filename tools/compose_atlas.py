"""Synchronise the shared controls of the landing pages and detailed research pages."""
import argparse
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / 'site'


def compose(de):
    source = (SITE / ('suche.html' if de else 'search.html')).read_text(encoding='utf-8')
    path = SITE / ('index.html' if de else 'en.html')
    home = path.read_text(encoding='utf-8')
    # The book and lab use the same accessible markup, assets, data and event handlers.
    for name, start, end in [
        ('solar', '<section id="sonne"', '\n        </div>\n      </li>'),
        ('intro', '<div class="atlas-intro">', '\n        </div>\n          <div id="scan-progress"'),
        ('progress', '<div id="scan-progress"', '\n      </div>\n      <div class="atlas-tools"'),
        ('filters', '<div class="atlas-tools"', '\n      <div class="world">'),
        ('catalogue', '<aside id="catalogue"', '\n        <figure class="orbital">'),
        ('orbit', '<figure class="orbital">', '\n        <div id="inspector">'),
        ('inspector', '<div id="inspector">', '\n      </div>\n      <div class="field-notes">'),
    ]:
        first = source.index(start)
        fragment = source[first:source.index(end, first)]
        if name == 'progress':
            progress = fragment
            continue
        if name == 'orbit':
            position = fragment.index('<div class="tide"')
            fragment = fragment[:position] + progress + '\n          ' + fragment[position:]
        if name == 'inspector':
            fragment = fragment.replace('<h3 id="record-name" tabindex="-1"></h3>',
                                        '<h2 id="record-name" tabindex="-1"></h2>')
        a, b = '<!-- ' + name + ' -->', '<!-- /' + name + ' -->'
        before, tail = home.split(a)
        _, after = tail.split(b)
        home = before + a + '\n' + fragment + '\n' + b + after
    return path, home


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for lang in (True, False):
        path, text = compose(lang)
        if args.write:
            path.write_text(text, encoding='utf-8')
        elif path.read_text(encoding='utf-8') != text:
            raise SystemExit('Run python tools/compose_atlas.py --write')
