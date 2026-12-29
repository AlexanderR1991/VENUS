"""Build the bilingual site's searchable catalogue from the two German reading guides."""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
GUIDES = ROOT / 'research' / 'jelitto'
OUTPUT = ROOT / 'site' / 'media' / 'jelitto.json'
LINK = re.compile(r'\[([^\]]+)\]\((https://[^\s)]+)\)')


def catalogue():
    entries = []
    for field in ('physik', 'pyramiden'):
        path = GUIDES / f'jelitto-{field}.md'
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.startswith('## '):
                chapter = line[3:]
            if not re.match(r'^\|\s*\d+\s*\|', line):
                continue
            number, date, *cells = (cell.strip() for cell in line.strip('|').split('|'))
            content = ' · '.join(cells).replace('*', '')
            links = LINK.findall(content)
            description = LINK.sub(r'\1', content if field == 'pyramiden' else ' · '.join(cells[:-1]))
            if not links or '](' in LINK.sub('', content) or not description:
                raise ValueError(f'Check reference {number} in {path}')
            entries.append(dict(id=int(number), field=field, chapter=chapter, date=date,
                                description=description.replace('*', ''), links=links))
    entries.sort(key=lambda e: e['id'])
    if [e['id'] for e in entries] != list(range(1,174)):
        raise ValueError('Nos. 1–173 must each appear exactly once.')
    if sum(e['field'] == 'pyramiden' for e in entries) != 44:
        raise ValueError('Expected 44 works on the pyramids.')
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    entries = catalogue()
    content = '[\n' + ',\n'.join(json.dumps(row, ensure_ascii=False) for row in entries) + '\n]\n'
    if args.check:
        if OUTPUT.read_text(encoding='utf-8') != content:
            raise SystemExit('Catalogue differs from the guides. Run python tools/jelitto_index.py')
    else:
        OUTPUT.write_text(content, encoding='utf-8')
    print(f'{len(entries)} works with {sum(len(row["links"]) for row in entries)} references')


if __name__ == '__main__':
    main()
