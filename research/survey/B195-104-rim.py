"""One fixed image across the V195-106/107 boundary with the LPI 222 reference."""
import argparse
from base64 import b64encode
from io import BytesIO

import numpy as np

from tools import crater_context, survey, survey_grid as g, survey_review as review
from tools import visual_review, visual_sheets

JOB = 'B195-104'
OUTPUT = g.SURVEY / (JOB + '-rim.svg')


def figure():
    rows = survey.batches(survey.products()[0])[JOB]
    numeric = g.read(review.path_for(JOB, review.method()))
    review.validate(numeric, JOB, rows, review.method())
    visual = g.read(visual_review.path(JOB, visual_review.method()))
    visual_review.validate(visual, rows, numeric, visual_review.method())
    a, b = rows[2:4]
    if a['boundsDeg']['east'] != b['boundsDeg']['west'] or a['shape'] != b['shape']:
        raise ValueError('Different boundary')
    h, w = a['shape']
    x0, y0 = w - 300, (h - 600)//2
    raw = np.hstack([visual_sheets.grid(r, 'Left') for r in numeric['records'][2:4]])
    frame = raw[y0:y0+600, x0:x0+600]
    if frame.shape != (600, 600) or not np.isfinite(frame).all():
        raise ValueError('Incomplete frame')
    buffer = BytesIO()
    visual_sheets.overview(frame, 1).save(buffer, format='JPEG', quality=91, optimize=True)
    data = b64encode(buffer.getvalue()).decode()
    _, lat, east, radius, _ = next(r for r in crater_context.catalogue() if r[0] == 222)
    box = a['boundsDeg']
    cx = w*(east-box['west'])/(box['east']-box['west']) - x0
    cy = h*(box['north']-lat)/(box['north']-box['south']) - y0
    points = []
    for i, row in enumerate((a, b)):
        note = visual['records'][i+2]['views']['Left']['observation']
        x, y = visual_review.coordinates(row, note)[:2]
        points.append(f'<circle cx="{i*w+x+.5-x0}" cy="{y+.5-y0}" r="11"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="600" height="652" viewBox="0 0 600 652">
<title>V195-106 und V195-107 · linker Blick · 45 km × 45 km</title>
<desc>Gold markiert die Erstlesung, Türkis den Katalogkreis von LPI 222. Die Fenstergrenze verläuft senkrecht durch die Bildmitte.</desc>
<rect width="600" height="652" fill="#121c28"/>
<image width="600" height="600" href="data:image/jpeg;base64,{data}"/>
<g fill="none" stroke="#65f8ec" stroke-width="2">
<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{radius/.075:.2f}" stroke-dasharray="7 5"/>
<path d="M{cx-8:.2f} {cy:.2f}h16m-8 -8v16"/>
</g>
<g fill="none" stroke="#ffd258" stroke-width="3">{''.join(points)}</g>
<path d="M300 0v18M300 582v18" stroke="white" stroke-width="3"/>
<g font-size="16" font-family="sans-serif" fill="white">
<text x="16" y="632">V195-106</text><text x="584" y="632" text-anchor="end">V195-107</text>
<text x="300" y="632" text-anchor="middle" fill="#65f8ec">LPI 222 · Ø 26,7 km</text>
</g></svg>
'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    svg = figure()
    if args.write:
        with OUTPUT.open('x', encoding='utf-8') as stream:
            stream.write(svg)
    elif svg != OUTPUT.read_text(encoding='utf-8'):
        raise SystemExit('Different crater figure')
    print(JOB, g.digest(svg.encode()))
