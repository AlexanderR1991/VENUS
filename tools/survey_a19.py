"""Generate the A19 measurement diagram from two verified FMAP grids, offline."""
import argparse
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

import cv2 as cv
import numpy as np

from tools import module_rows as rows
from tools.edge_trial import bounds, read_json
from tools.pyramid_atlas import ROOT, point
from tools.pyramid_survey import read_cached
from tools.replay_modules import LOOKS, REPORT

SVG = ROOT/'research/survey/A19.svg'
PAIRS = ((0, 1), (0, 2), (1, 2), (0, 3), (1, 3), (2, 3))


def measure():
    cv.setNumThreads(1)
    tile, = [t for t in read_json(ROOT/'research/paired/artemis.json') if t['id'] == 'A19']
    rec, = [r for r in read_json(REPORT)['records'] if r['id'] == 'A19']
    hit, = rec['Left']['hits']
    x, y, dx, dy = [hit[k] for k in ('x', 'y', 'dx', 'dy')]
    meta = dict(window=tile['window'], **bounds(tile['window']))
    xx, yy = x+np.arange(4)*dx, y+np.arange(4)*dy
    coords = [point(dict(x=int(a), y=int(b), side_px=0), meta, rec['shape'])
              for a, b in zip(xx, yy)]
    report = dict(step=[dx, dy], distance_km=math.hypot(dx, dy)*.075,
                  azimuth=math.degrees(math.atan2(dx, -dy)) % 360,
                  points=[[p['lat'], p['lon_e']] for p in coords])
    for look in LOOKS:
        if tile[look] != rec['sha256'][look] or tile['window'] != rec['window']:
            raise ValueError('Replay and A19 manifest disagree')
        grid = read_cached(dict(meta, stem='A19-'+look, sha256=tile[look]))
        if list(grid.shape) != rec['shape']:
            raise ValueError('Unexpected A19 shape')
        data = rows.prepare(grid)
        fixed = rows.assess(data, x, y, dx, dy)
        target = hit if look == 'Left' else hit['opposite']
        if not fixed or any(target[k] != value for k, value in fixed.items()):
            raise ValueError('Cannot reproduce fixed pose: '+look)
        d, textured = rows.patches(data, xx, yy)
        samples = data[0][yy[:, None]+rows.DY, xx[:, None]+rows.DX]
        scores = [round(float(d[i] @ d[j]), 5) for i, j in PAIRS]
        offsets = [rows.assess(data, x+i, y+j, dx, dy)
                   for i in range(-2, 3) for j in range(-2, 3)]
        valid = [o for o in offsets if o is not None]
        report[look] = dict(scores=scores, std=[round(float(s), 2) for s in samples.std(1)],
                            textured=int(textured.sum()), valid=len(valid),
                            passed=sum(o['passed'] for o in valid))
    return report


def fmt(value, digits=2):
    return f'{value:.{digits}f}'.replace('.', ',').replace('-', '−')


def diagram(report):
    ink, muted, rule = '#122e40', '#486474', '#cedadd'
    left, right, bg = '#006d65', '#a74423', '#f9fbfa'
    output = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="660" '
              'viewBox="0 0 1120 660" role="img" aria-labelledby="title desc">',
              '<title id="title">A19 · Die Reihe erscheint nur im Linksblick</title>',
              '<desc id="desc">Lage der vier Messpunkte mit sieben Kontrollstellen. '
              'Alle sechs Korrelationen erreichen links die Schwelle 0,82, rechts keine.</desc>',
              '<style>text{font-family:Arial,Helvetica,sans-serif;font-variant-numeric:tabular-nums}</style>',
              f'<rect width="1120" height="660" fill="{bg}"/>']
    add = output.append

    def text(x, y, value, size=16, color=ink, weight=400, align='start'):
        add(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
            f'fill="{color}" font-weight="{weight}">{escape(str(value))}</text>')

    def line(x, y, a, b, color=rule, width=1, dash=''):
        extra = f' stroke-dasharray="{dash}"' if dash else ''
        add(f'<line x1="{x}" y1="{y}" x2="{a}" y2="{b}" stroke="{color}" '
            f'stroke-width="{width}"{extra}/>')

    def marker(x, y, kind):
        if kind == 'left':
            add(f'<circle cx="{x}" cy="{y}" r="6" fill="{left}"/>')
        elif kind == 'right':
            add(f'<path d="M{x} {y-7}l7 7-7 7-7-7z" fill="{right}"/>')
        elif kind == 'control':
            add(f'<circle cx="{x}" cy="{y}" r="5" fill="{bg}" stroke="{muted}" stroke-width="2"/>')
        else:
            add(f'<rect x="{x-5}" y="{y-5}" width="10" height="10" fill="{bg}" '
                f'stroke="{muted}" stroke-width="2"/>')

    text(40, 36, 'VENUS     /     MAGELLAN     /     ARTEMIS     /     A19', 14, left, 700)
    text(40, 82, 'Vier ähnliche Muster in nur einer Blickrichtung', 35, ink, 700)
    line(40, 107, 1080, 107)
    text(40, 148, 'Lage der Messpunkte', 21, ink, 700)
    text(40, 176, 'Lokales 75-m-Raster · Norden oben', 15, muted)
    line(400, 132, 400, 531)
    dx, dy = report['step']
    scale = 1.15
    pitch = math.hypot(dx, dy)
    ox = round(-28*dy/pitch)
    oy = round(28*dx/pitch)

    def xy(i, side=0):
        return round(121+scale*(dx*i+ox*side), 2), round(484+scale*(dy*i+oy*side), 2)

    line(*xy(0), *xy(3), left, 2)
    for i in (0, 3):
        line(*xy(i, -1), *xy(i, 1), muted, 1.5, '4 3')
        for s in (-1, 1):
            marker(*xy(i, s), 'control')
    for i in (.5, 1.5, 2.5):
        marker(*xy(i), 'gap')
    for i in range(4):
        x, y = xy(i)
        add(f'<circle cx="{x}" cy="{y}" r="13" fill="{left}"/>')
        text(x, y+5, i+1, 15, '#fff', 700, 'middle')
    text(240, 304, fmt(report['distance_km'])+' km', 22, ink, 700)
    text(240, 328, 'je Schritt', 15, muted)
    marker(227, 384, 'control')
    text(243, 389, 'Seitenprobe', 15, muted)
    marker(227, 416, 'gap')
    text(243, 421, 'Zwischenraum', 15, muted)
    end = round(239+5/.075*scale, 2)
    line(239, 490, end, 490, ink, 2)
    for x in (239, end):
        line(x, 485, x, 495, ink, 2)
    text(239, 516, '5 km', 15, ink)
    text(436, 148, 'Korrelation der sechs Paare', 21, ink, 700)
    text(436, 176, 'Je Messpunkt 49 geglättete Radarwerte', 15, muted)
    text(436, 218, 'Paar', 15, muted, 700)
    marker(918, 213, 'left')
    text(932, 218, 'Links', 15, left, 700)
    marker(1008, 213, 'right')
    text(1022, 218, 'Rechts', 15, right, 700)

    def axis(value):
        return round(697+191*value, 2)

    for value in (-1, -.5, 0, .5, 1):
        x = axis(value)
        line(x, 237, x, 488, rule if value else muted)
        text(x, 514, fmt(value, 1), 14, muted, 400, 'middle')
    x = axis(rows.LIMIT)
    line(x, 226, x, 488, left, 1.5, '5 4')
    text(x, 218, 'Schwelle '+fmt(rows.LIMIT), 14, left, 700, 'middle')
    for i, (a, b) in enumerate(PAIRS):
        y = 256+i*42
        text(436, y+5, f'{a+1} – {b+1}', 16, ink, 700)
        line(axis(-1), y, axis(1), y)
        for view, kind, color, tx in zip(LOOKS, ('left', 'right'), (left, right), (971, 1070)):
            score = report[view]['scores'][i]
            marker(axis(score), y, kind)
            text(tx, y+5, fmt(score, 3), 16, color, 700, 'end')
    line(40, 548, 1080, 548)
    text(40, 583, 'Lageprobe', 19, ink, 700)
    text(40, 608, 'Die gesamte Reihe wird um bis zu zwei Rasterzellen je Achse verschoben.', 15, muted)
    for x, look, color, label in [(740, 'Left', left, 'Links'), (915, 'Right', right, 'Rechts')]:
        v = report[look]
        text(x, 580, label, 15, color, 700)
        text(x, 611, f"{v['passed']} / {v['valid']}", 28, color, 700)
    text(40, 639, 'NASA/JPL · USGS Magellan FMAP · A19 · Prüfung einer Bildähnlichkeit', 13, muted)
    add('</svg>')
    return '\n'.join(output)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--out', type=Path, help='Create new SVG')
    mode.add_argument('--check', action='store_true', help='Compare published SVG')
    opt = parser.parse_args()
    data = measure()
    result = diagram(data)
    if opt.check:
        if SVG.read_text(encoding='utf-8') != result:
            raise SystemExit('A19 diagram changed')
    else:
        with opt.out.open('x', encoding='utf-8') as out:
            out.write(result)
    print(json.dumps(data, allow_nan=False))


if __name__ == '__main__':
    main()
