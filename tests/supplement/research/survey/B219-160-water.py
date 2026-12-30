"""GTDR cell centres inside the B219-160 FMAP strip. Offline, no added area."""
import argparse
from html import escape
import json
import math
from pathlib import Path

import numpy as np

from tools import survey_grid as g, visual_priority as priority
from tools.scan_footprints import extent
from tools.scan_progress import RADIUS_KM

JOB = 'B219-160'
OUTPUT = Path(__file__).with_suffix('.json')
SVG = g.ROOT / 'site/media/radar' / (JOB+'-water.svg')
GELS = (100, 310, 500, 700)
MISSING = -32768


def classify(z, level):
    if z is None or z == MISSING:
        return 'missing'
    return 'dry' if z >= level else 'wet'


def summary(values, levels):
    heights = np.asarray(values).ravel()
    valid = heights[heights != MISSING]
    return dict(cells=len(heights), missing=len(heights)-len(valid),
                minM=int(valid.min()) if valid.size else None,
                maxM=int(valid.max()) if valid.size else None,
                scenarios={gel: dict(dry=int((valid >= h).sum()), wet=int((valid < h).sum()))
                           for gel, h in levels.items()})


def metres(z):
    return None if z == MISSING else int(z)


def strip(z, levels, job=JOB):
    source = g.read(g.ROOT/'atlas/sources.json')
    transform = source['Left']['transform']
    if transform != source['Right']['transform']:
        raise ValueError('Different FMAP footprints')
    boxes = {t['id']: extent(t['window'], transform) for t in g.windows(job)}
    first, *_, last = boxes.values()
    bounds = dict(first, east=last['east'])
    h, w = z.shape
    lat = 90-(np.arange(h)+.5)*180/h
    lon = ((np.arange(w)+.5)*360/w - 180) % 360
    rows = np.flatnonzero((bounds['south'] < lat) & (lat <= bounds['north']))
    cols = np.flatnonzero((bounds['west'] <= lon) & (lon < bounds['east']))
    grouped, windows = [], {}
    for key, b in boxes.items():
        if (b['north'], b['south']) != (bounds['north'], bounds['south']):
            raise ValueError('Non-horizontal strip')
        inside = cols[(lon[cols] >= b['west']) & (lon[cols] < b['east'])]
        grouped.extend(inside.tolist())
        windows[key] = dict(boundsDeg=b, columns=inside.tolist(), **summary(z[np.ix_(rows, inside)], levels))
    if grouped != cols.tolist() or (len(rows) != 3 if job == JOB else not len(rows)) or not np.all(np.diff(cols) == 1):
        raise ValueError('Ambiguous projection for '+job)
    mid = (bounds['north']+bounds['south'])/2
    km = math.radians(RADIUS_KM)*math.cos(math.radians(mid))
    values = z[np.ix_(rows, cols)]
    return dict(job=job, method='gtdr-cell-centres-v1', addedAreaKm2=0,
                inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes())
                             for p in (priority.TERRAIN, priority.SCENARIOS, g.ROOT/'atlas/sources.json')},
                boundsDeg=bounds, referenceRadiusKm=RADIUS_KM, referenceLatitudeDeg=mid,
                lengthKm=round(km*(bounds['east']-bounds['west']), 6),
                levelsM=levels, primaryGELm=310, summary=summary(values, levels), windows=windows,
                rows=rows.tolist(), latDeg=lat[rows].tolist(), columns=cols.tolist(),
                lonEastDeg=lon[cols].tolist(), heightsM=[[metres(v) for v in row] for row in values],
                limits=['GTDR centres in [west,east) and (south,north], zero-based rows and columns.',
                        'Cell counts, no area weighting, no FMAP validity mask. Heights in metres.',
                        'Dry at or above the model level. Unknown heights are excluded from both classes.',
                        'Hypothetical water on current relief, no evidence of a past shoreline.'])


def profile(doc):
    """Same longitude transform for samples, FMAP window edges and model classes."""
    bounds = doc['boundsDeg']
    left, right, top, bottom = 84, 1004, 97, 427
    ink, faint, aqua, gold = '#edf3f4', '#b0bfc6', '#6ee6de', '#ffd097'
    colours = (gold, ink, '#d7a4fe')
    levels = doc['levelsM']
    main = str(doc['primaryGELm'])
    def x(lon):
        return left+(lon-bounds['west'])*(right-left)/(bounds['east']-bounds['west'])

    def y(alt):
        return bottom-(alt-250)*(bottom-top)/1250

    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="620" viewBox="0 0 1200 620">',
           '<title>Magellan GTDR · B219-160 · 35.596°–35.947° S · GEL 310 m</title>',
           '<rect width="1200" height="620" fill="#0b1218"/>',
           '<g font-family="DejaVu Sans, sans-serif" font-variant-numeric="tabular-nums">']

    def text(a, b, label, colour=ink, size=20, anchor='middle', weight=400):
        out.append(f'<text x="{a:.2f}" y="{b:.2f}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{colour}">{escape(str(label))}</text>')

    def line(a, b, c, d, colour, width=1, dash='none'):
        out.append(f'<path d="M{a:.2f},{b:.2f}L{c:.2f},{d:.2f}" stroke="{colour}" '
                   f'stroke-width="{width}" stroke-dasharray="{dash}"/>')

    def point(a, b, i, r):
        body = (f'<circle r="{r}"/>', f'<rect x="{-r}" y="{-r}" width="{2*r}" height="{2*r}"/>',
                f'<path d="M0,{-r*1.4}L{r*1.4},0 0,{r*1.4} {-r*1.4},0Z"/>')
        out.append(f'<g transform="translate({a:.2f} {b:.2f})" fill="{colours[i]}" '
                   f'stroke="#0b1218" stroke-width="1">{body[i]}</g>')

    text(24, 39, 'GTDR   /   '+JOB, ink, 25, 'start', 700)
    for i, lat in enumerate(doc['latDeg']):
        a = 525+i*244
        line(a-23, 31, a+23, 31, colours[i], 3)
        point(a, 31, i, 6)
        text(a+35, 39, f'{abs(lat):.3f}° S', colours[i], 22, 'start')
    line(24, 57, 1176, 57, '#283842')
    text(69, 84, 'z (m)', faint, 18, 'end')
    text(1056, 84, 'GEL (m)', faint, 18)
    text(1144, 84, 'h (m)', faint, 18)
    water = y(levels[main])
    out.append(f'<rect x="{left}" y="{water:.2f}" width="{right-left}" '
               f'height="{bottom-water:.2f}" fill="#103039"/>')
    for z in range(250, 1501, 250):
        line(left, y(z), right, y(z), '#304450')
        text(69, y(z)+6, z, faint, 18, 'end')
    for key, window in doc['windows'].items():
        a, b = [x(window['boundsDeg'][edge]) for edge in ('west', 'east')]
        text((a+b)/2, 84, key[-3:], ink, 20, weight=700)
        line(a, top, a, bottom, '#405360')
    line(right, top, right, bottom, '#405360')
    for gel, h in levels.items():
        colour = aqua if gel == main else '#a0b7c1'
        line(left, y(h), right+16, y(h), colour, 2 if gel == main else 1.4,
             'none' if gel == main else '7 6')
        text(1056, y(h)+7, gel, colour, 21, weight=700)
        text(1144, y(h)+7, round(h), colour, 21)
    for i, row in enumerate(doc['heightsM']):
        prev = None
        for lon, value in zip(doc['lonEastDeg'], row, strict=True):
            if value is None:
                prev = None
                continue
            a, b = x(lon), y(value)
            if prev:
                line(*prev, a, b, colours[i], 2.5)
            prev = (a, b)
    for i, row in enumerate(doc['heightsM']):
        for lon, value in zip(doc['lonEastDeg'], row, strict=True):
            if value is not None:
                point(x(lon), y(value), i, 3.8)
    for n in range(5):
        a = left+(right-left)*n/4
        line(a, bottom, a, bottom+8, faint, 2)
        text(a, bottom+31, round(doc['lengthKm']*n/4), faint)
    text(right+37, bottom+31, 'km', faint, anchor='start')
    line(24, 477, 1176, 477, '#283842')
    fill = dict(dry='#bd8550', wet=aqua, missing='#75828b')
    for i, row in enumerate(doc['heightsM']):
        b = 501+24*i
        point(54, b, i, 7)
        for lon, value in zip(doc['lonEastDeg'], row, strict=True):
            state = classify(value, levels[main])
            out.append(f'<rect x="{x(lon)-6.5:.2f}" y="{b-9}" width="13" height="18" '
                       f'rx="2" fill="{fill[state]}"/>')
    counts = doc['summary']['scenarios'][main]
    text(1102, 506, f'GEL {main} m', aqua, 20, weight=700)
    for label, colour, key, b in [('z ≥ h', gold, 'dry', 532), ('z < h', aqua, 'wet', 557)]:
        text(1032, b, label, colour, 21, 'start')
        text(1171, b, counts[key], colour, 21, 'end', 700)
    for key, window in doc['windows'].items():
        b = window['boundsDeg']
        text(x((b['west']+b['east'])/2), 594, key[-3:], faint, 19)
        line(x(b['west']), 564, x(b['west']), 596, '#405360')
    line(right, 564, right, 596, '#405360')
    return '\n'.join(out+['</g>', '</svg>', ''])


def terrain():
    z, all_levels = priority.load_terrain()
    levels = {str(gel): all_levels[gel] for gel in GELS}
    return strip(z, levels), z


def neighbours(z, row, col, levels):
    """Include all eight immediate cells, even outside the selected strip."""
    around = {}
    for d, j, i in [('N', -1, 0), ('NE', -1, 1), ('E', 0, 1), ('SE', 1, 1),
                    ('S', 1, 0), ('SW', 1, -1), ('W', 0, -1), ('NW', -1, -1)]:
        around[d] = metres(z[row+j, (col+i) % z.shape[1]]) if 0 <= row+j < len(z) else None
    own = metres(z[row, col])
    states = {}
    for gel, h in levels.items():
        state = classify(own, h)
        changed = [d for d, v in around.items()
                   if own is not None and v is not None and classify(v, h) != state]
        states[gel] = dict(state=state, different=changed)
    return dict(row=row, column=col, heightM=own, adjacentM=around, scenarios=states)


def attach_marks(doc, z, job=JOB):
    from tools import survey, survey_review as review, visual_review as visual
    registered = survey.batches(survey.products()[0])[job]
    evidence = g.read(review.path_for(job, review.method()))
    review.validate(evidence, job, registered, review.method())
    source = visual.path(job, visual.method())
    signed = g.read(source)
    visual.validate(signed, registered, evidence, visual.method())
    doc['inputSHA256'][source.relative_to(g.ROOT).as_posix()] = g.digest(source.read_bytes())
    marks = {}
    for window, record in zip(registered, signed['records'], strict=True):
        for side, view in record['views'].items():
            if 'followUp' not in view:
                continue
            x, y, lat, lon = visual.coordinates(window, view['observation'])
            r = math.floor(z.shape[0]*(.5-lat/180))
            c = math.floor(z.shape[1]*(1.5+lon/360)) % z.shape[1]
            loc = neighbours(z, r, c, doc['levelsM'])
            if loc['heightM'] != view['heightM']:
                raise ValueError('Different GTDR cell at '+window['id'])
            in_window = r in doc['rows'] and c in doc['windows'][window['id']]['columns']
            marks[view['sha256'][:8]] = dict(window=window['id'], look=side, x=x, y=y,
                                            lat=lat, lonEast=lon, cellCentreInWindow=in_window, **loc)
    doc['marks'] = marks
    doc['limits'].append('Atlas marks use the containing GTDR cell. Its centre may be outside the window. '
                         'Different lists adjacent cells in the opposite model class. Unknown heights are null.')


def run():
    doc, z = terrain()
    attach_marks(doc, z)
    svg = profile(doc)
    doc['profile'] = dict(path=SVG.relative_to(g.ROOT).as_posix(), sha256=g.digest(svg.encode()))
    return doc, svg


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Create missing outputs, never replace files')
    args = parser.parse_args()
    result, image = run()
    for path, body in [(SVG, image), (OUTPUT, json.dumps(result, indent=2, allow_nan=False)+'\n')]:
        if args.write and not path.exists():
            with path.open('xb') as handle:
                handle.write(body.encode())
        if path.read_bytes() != body.encode():
            raise SystemExit('Model comparison differs in '+path.name)
    print(JOB, g.identity(result), result['summary'], len(result['marks']), 'atlas marks')
