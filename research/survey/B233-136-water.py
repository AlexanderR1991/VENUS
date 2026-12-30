"""GTDR comparison at fixed cell centres. Offline, no new radar area."""
import argparse
from html import escape
from itertools import pairwise
import json
import math
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as priority
from tools.scan_footprints import extent
from tools.scan_progress import RADIUS_KM


JOB = 'B233-136'
COMPARISONS = {'B161-232': 'dry', 'B151-320': 'control', 'B219-160': 'previous'}
OUTPUT = Path(__file__).with_suffix('.json')
SVG = g.ROOT / 'site/media/radar' / (JOB+'-water.svg')
PREVIOUS = g.SURVEY/'B219-160-water.py'
water = runpy.run_path(str(PREVIOUS))
LEFT, RIGHT, TOP, BOTTOM = 84, 1004, 97, 427
LOW, HIGH = 670, 970
ROW_Y = (501, 525, 549)


def summary(values, levels):
    """Retain the original counts. Missing cells enter neither fractions nor changes."""
    result = water['summary'](values, levels)
    known = result['cells']-result['missing']
    for counts in result['scenarios'].values():
        counts['wetFraction'] = round(counts['wet']/known, 6) if known else None
    if not all(a < b for a, b in pairwise(levels.values())):
        raise ValueError('Expected rising model levels')
    result['dryToWet'] = {
        a+'-'+b: int(np.count_nonzero((values != water['MISSING']) &
                                       (levels[a] <= values) & (values < levels[b])))
        for a, b in pairwise(levels)}
    return result


def strip(job, z, levels, transform):
    """Select centre coordinates with the same half-open edges as B219-160."""
    boxes = {t['id']: extent(t['window'], transform) for t in g.windows(job)}
    first, *_, last = boxes.values()
    bounds = dict(first, east=last['east'])
    h, w = z.shape
    lat = 90-(np.arange(h)+.5)*180/h
    lon = ((np.arange(w)+.5)*360/w - 180) % 360
    rows = np.flatnonzero((bounds['south'] < lat) & (lat <= bounds['north']))
    cols = np.flatnonzero((bounds['west'] <= lon) & (lon < bounds['east']))
    windows, grouped = {}, []
    for key, box in boxes.items():
        if (box['north'], box['south']) != (bounds['north'], bounds['south']):
            raise ValueError('Non-horizontal strip')
        inside = cols[(lon[cols] >= box['west']) & (lon[cols] < box['east'])]
        grouped.extend(inside.tolist())
        windows[key] = dict(boundsDeg=box, columns=inside.tolist(),
                            **summary(z[np.ix_(rows, inside)], levels))
    if grouped != cols.tolist() or len(rows) != 3 or not len(cols) or not np.all(np.diff(cols) == 1):
        raise ValueError('Ambiguous projection for '+job)
    mid = (bounds['north']+bounds['south'])/2
    length = math.radians(bounds['east']-bounds['west'])*RADIUS_KM*math.cos(math.radians(mid))
    values = z[np.ix_(rows, cols)]
    return dict(job=job, addedAreaKm2=0, boundsDeg=bounds, referenceLatitudeDeg=mid,
                lengthKm=round(length, 6), summary=summary(values, levels), windows=windows,
                rows=rows.tolist(), latDeg=lat[rows].tolist(), columns=cols.tolist(),
                lonEastDeg=lon[cols].tolist(), heightsM=[[water['metres'](v) for v in row] for row in values])


def terrain():
    z, all_levels = priority.load_terrain()
    levels = {str(gel): all_levels[gel] for gel in water['GELS']}
    sources = g.ROOT/'atlas/sources.json'
    source = g.read(sources)
    transform = source['Left']['transform']
    if transform != source['Right']['transform']:
        raise ValueError('Different FMAP footprints')
    doc = strip(JOB, z, levels, transform)
    inputs = (priority.TERRAIN, priority.SCENARIOS, sources, PREVIOUS)
    doc.update(method='gtdr-cell-centres-v1', group='coast', referenceRadiusKm=RADIUS_KM,
               inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in inputs},
               levelsM=levels, primaryGELm=310,
               comparisons={job: dict(group=group, **strip(job, z, levels, transform))
                            for job, group in COMPARISONS.items()},
               limits=['Zero-based GTDR centres in [west,east) and (south,north]. No radar validity mask.',
                       'Fraction below each model level among known heights, without area weighting.',
                       'Dry includes equality. Changes count the same cells between successive levels.',
                       'The four selected strips are not a representative sample of Venus.',
                       'Hypothetical water on present relief, no evidence of a past shoreline.'])
    return doc, z


def x_coord(bounds, lon):
    return round(LEFT+(lon-bounds['west'])*(RIGHT-LEFT)/(bounds['east']-bounds['west']), 2)


def y_coord(height):
    return round(BOTTOM-(height-LOW)*(BOTTOM-TOP)/(HIGH-LOW), 2)


def position(doc, row, col):
    """Return SVG viewBox coordinates of the actual sample and its class swatch."""
    if row not in doc['rows'] or col not in doc['columns']:
        return dict(profileXY=None, stripXY=None)
    i, j = doc['rows'].index(row), doc['columns'].index(col)
    x = x_coord(doc['boundsDeg'], doc['lonEastDeg'][j])
    h = doc['heightsM'][i][j]
    return dict(profileXY=None if h is None else [x, y_coord(h)], stripXY=[x, ROW_Y[i]])


def attach_marks(doc, z):
    """Only the main strip uses signed marks. Comparison strips stay independent of FMAP views."""
    from tools import survey, survey_review as review, visual_review as visual
    version = g.version()
    receipt = g.receipt(JOB, version)
    batch = g.read(receipt)
    g.validate(batch, version)
    links = [receipt.relative_to(g.ROOT).as_posix()]*len(g.METHODS)
    registered = []
    for rec in batch['records']:
        item = survey.examine(rec['standard'], rec['tile'], rec['refined'], rec['modules'], links, JOB)
        item['boundsDeg'] = doc['windows'][item['id']]['boundsDeg']
        registered.append(item)
    spec = review.method()
    numeric = review.path_for(JOB, spec)
    evidence = g.read(numeric)
    review.validate(evidence, JOB, registered, spec)
    source = visual.path(JOB, visual.method())
    signed = g.read(source)
    visual.validate(signed, registered, evidence, visual.method())
    for path in (receipt, numeric, source):
        doc['inputSHA256'][path.relative_to(g.ROOT).as_posix()] = g.digest(path.read_bytes())
    marks = {}
    for window, record in zip(registered, signed['records'], strict=True):
        for side, view in record['views'].items():
            if 'followUp' not in view:
                continue
            x, y, lat, lon = visual.coordinates(window, view['observation'])
            row = math.floor(z.shape[0]*(.5-lat/180))
            col = math.floor(z.shape[1]*(1.5+lon/360)) % z.shape[1]
            cell = water['neighbours'](z, row, col, doc['levelsM'])
            code = view['sha256'][:8]
            if cell['heightM'] != view['heightM'] or code in marks:
                raise ValueError('Ambiguous GTDR cell at '+window['id'])
            inside = row in doc['rows'] and col in doc['windows'][window['id']]['columns']
            marks[code] = dict(window=window['id'], look=side, x=x, y=y, lat=lat, lonEast=lon,
                               cellCentreInWindow=inside, **cell, **position(doc, row, col))
    doc['marks'] = marks
    doc['limits'].append('A mark uses its containing cell. Different lists neighbours in the opposite '
                         'class, including cells beyond the strip. Unknown heights are null. SVG positions '
                         'refer to cell centres, null if outside the strip or if no height can be plotted.')


def profile(doc):
    """Three parallel GTDR rows at true horizontal positions. Only 310 m lies on the vertical scale."""
    ink, faint, aqua, gold = '#edf3f4', '#b0bfc6', '#6ee6de', '#ffd097'
    colours = (gold, ink, '#d7a4fe')
    levels = doc['levelsM']
    main = str(doc['primaryGELm'])
    counts = doc['summary']['scenarios'][main]

    def x(lon):
        return x_coord(doc['boundsDeg'], lon)

    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="620" viewBox="0 0 1200 620">',
           '<title>Magellan GTDR · B233-136 · 43.079°–43.625° S · GEL 310 m</title>',
           '<rect width="1200" height="620" fill="#0b1218"/>',
           '<g font-family="DejaVu Sans, sans-serif" font-variant-numeric="tabular-nums">']

    def text(a, b, label, colour=ink, size=20, anchor='middle', weight=400):
        out.append(f'<text x="{a:.2f}" y="{b:.2f}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{colour}">{escape(str(label))}</text>')

    def line(a, b, c, d, colour, width=1):
        out.append(f'<path d="M{a:.2f},{b:.2f}L{c:.2f},{d:.2f}" stroke="{colour}" '
                   f'stroke-width="{width}"/>')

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
    level = y_coord(levels[main])
    out.append(f'<rect x="{LEFT}" y="{level:.2f}" width="{RIGHT-LEFT}" '
               f'height="{BOTTOM-level:.2f}" fill="#103039"/>')
    for h in range(700, 951, 50):
        line(LEFT, y_coord(h), RIGHT, y_coord(h), '#304450')
        text(69, y_coord(h)+6, h, faint, 18, 'end')
    for key, window in doc['windows'].items():
        a, b = [x(window['boundsDeg'][edge]) for edge in ('west', 'east')]
        text((a+b)/2, 84, key[-3:], ink, 20, weight=700)
        line(a, TOP, a, BOTTOM, '#405360')
        text((a+b)/2, 594, key[-3:], faint, 19)
        line(a, 564, a, 596, '#405360')
    line(RIGHT, TOP, RIGHT, BOTTOM, '#405360')
    line(RIGHT, 564, RIGHT, 596, '#405360')
    line(LEFT, level, RIGHT+15, level, aqua, 2)
    for gel, y in [('700', 125), ('500', 157), (main, level), ('100', 397)]:
        h = levels[gel]
        arrow = '↑ ' if h > HIGH else '↓ ' if h < LOW else ''
        colour = aqua if gel == main else faint
        text(1056, y+7, gel, colour, 21, weight=700)
        text(1144, y+7, arrow+str(round(h)), colour, 21)
    for i, row in enumerate(doc['heightsM']):
        path = []
        move = True
        for lon, value in zip(doc['lonEastDeg'], row, strict=True):
            if value is None:
                move = True
                continue
            if not LOW <= value <= HIGH:
                raise ValueError('Profile would clip a height')
            path.append(('M' if move else 'L')+f'{x(lon):.2f},{y_coord(value):.2f}')
            move = False
        out.append(f'<path fill="none" stroke="{colours[i]}" stroke-width="2.4" '
                   f'stroke-linejoin="round" d="{"".join(path)}"/>')
    for n in range(5):
        a = LEFT+(RIGHT-LEFT)*n/4
        line(a, BOTTOM, a, BOTTOM+8, faint, 2)
        text(a, BOTTOM+31, round(doc['lengthKm']*n/4), faint)
    text(RIGHT+37, BOTTOM+31, 'km', faint, anchor='start')
    line(24, 477, 1176, 477, '#283842')
    fill = dict(dry='#bd8550', wet=aqua, missing='#75828b')
    for i, row in enumerate(doc['heightsM']):
        b = ROW_Y[i]
        point(54, b, i, 7)
        for lon, value in zip(doc['lonEastDeg'], row, strict=True):
            if value is not None:
                point(x(lon), y_coord(value), i, 3.6)
            state = water['classify'](value, levels[main])
            out.append(f'<rect x="{x(lon)-5.75:.2f}" y="{b-9}" width="11.5" height="18" '
                       f'rx="2" fill="{fill[state]}"/>')
    text(1102, 506, f'GEL {main} m', aqua, 20, weight=700)
    for label, colour, key, b in [('z ≥ h', gold, 'dry', 532), ('z < h', aqua, 'wet', 557)]:
        text(1032, b, label, colour, 21, 'start')
        text(1171, b, counts[key], colour, 21, 'end', 700)
    return '\n'.join(out+['</g>', '</svg>', ''])


def run():
    doc, z = terrain()
    attach_marks(doc, z)
    svg = profile(doc)
    doc['profile'] = dict(path=SVG.relative_to(g.ROOT).as_posix(), sha256=g.digest(svg.encode()),
                          viewBox=[0, 0, 1200, 620], box=[LEFT, TOP, RIGHT, BOTTOM],
                          elevationRangeM=[LOW, HIGH], rowY=list(ROW_Y))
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
