"""Small public comparison derived from the two fixed offline trials."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'research' / 'sidelook'
OUTPUT = ROOT / 'site' / 'media' / 'radar' / 'sensitivity.json'


def build():
    pilot = json.loads((LAB/'results.json').read_text(encoding='utf-8'))['totals']
    transfer = json.loads((LAB/'transfer.json').read_text(encoding='utf-8'))['totals']
    same = dict(A=pilot['fresh_A_40'], B=pilot['fresh_B_40'],
                two_tone=pilot['two_tone'], unaltered=pilot['unaltered'])
    return dict(pilot=same, strips=transfer['strips'], reverse=transfer['reverse'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true')
    args = parser.parse_args()
    text = json.dumps(build(), indent=2, allow_nan=False) + '\n'
    if args.write:
        OUTPUT.write_text(text, encoding='utf-8')
    elif text != OUTPUT.read_text(encoding='utf-8'):
        raise SystemExit('Refresh with python tools/sensitivity.py --write')
