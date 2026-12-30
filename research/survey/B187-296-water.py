"""GTDR at five fixed strips. All 71 slider positions and complete 3×3 neighbourhoods."""
import argparse
from html import escape
import json
import math
from pathlib import Path
import runpy

import numpy as np

from tools import survey_grid as g, visual_priority as priority


JOB = 'B187-296'
PREVIOUS = g.SURVEY/'B233-136-water.py'
SCALE = g.SURVEY/'B233-136-scale.py'
profile233 = runpy.run_path(str(PREVIOUS))
grid = profile233['water']
model = runpy.run_path(str(SCALE))['model']
COMPARISONS = {'B233-136': 'coast', **profile233['COMPARISONS']}
FIXED = ('300', '310', '320')
OUTPUT = Path(__file__).with_suffix('.json')
SVG = g.ROOT / 'site/media/radar' / (JOB+'-water.svg')
LEFT, RIGHT, TOP, BOTTOM = 84, 1004, 97, 427
LOW, HIGH = -1300, 5300
ROW_Y = (501, 525, 549)
x_coord = profile233['x_coord']


def series(heights, levels):
    """Count strictly below each model level. At GEL zero there is no water surface."""
    values = np.asarray(heights)
    known = np.sort(values[values != grid['MISSING']])
    if not len(known) or list(levels) != list(range(10, 701, 10)):
        raise ValueError('Need known heights and the full model')
    wet = [0]+np.searchsorted(known, list(levels.values()), side='left').tolist()
    change = np.diff(wet)
    if change.min() < 0:
        raise ValueError('Non-monotone inundation')
    peak = int(change.max())
    ties = [[int(i)*10, int(i+1)*10] for i in np.flatnonzero(change == peak)] if peak else []
    return dict(valid=len(known), wet=wet, peakChange=peak, intervalsGELm=ties,
                firstWetGELm=next((10*i for i, n in enumerate(wet) if n), None),
                allWetGELm=next((10*i for i, n in enumerate(wet) if n == len(known)), None),
                peakFraction=round(peak/len(known), 6),
                fixedChanges={'300-310': wet[31]-wet[30], '310-320': wet[32]-wet[31]})


def neighbours(z, row, col, levels, doc):
    result = grid['neighbours'](z, row, col, levels)
    directions = ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')
    dr = (-1, -1, 0, 1, 1, 1, 0, -1)
    dc = (0, 1, 1, 1, 0, -1, -1, -1)
    result['outsideStrip'] = [d for d, j, i in zip(directions, dr, dc, strict=True)
                              if row+j not in doc['rows'] or (col+i) % z.shape[1] not in doc['columns']]
    return result


def census(doc, z, levels):
    """Never infer isolation by counting only neighbours visible in the transect."""
    selected = {k: levels[k] for k in FIXED}
    isolated = {k: dict(wet=0, dry=0, cells=[]) for k in FIXED}
    incomplete, details = [], []
    windows = {c: key for key, win in doc['windows'].items() for c in win['columns']}
    for r in doc['rows']:
        for c in doc['columns']:
            cell = neighbours(z, r, c, selected, doc)
            h = cell['heightM']
            if h is None or None in cell['adjacentM'].values():
                incomplete.append([r, c])
                continue
            single = False
            for key, state in cell['scenarios'].items():
                if len(state['different']) == 8:
                    isolated[key][state['state']] += 1
                    isolated[key]['cells'].append([r, c])
                    single = True
            if single or (doc['job'] == JOB and selected['300'] <= h < selected['320']):
                details.append(dict(window=windows[c], **cell))
    return dict(complete=len(doc['rows'])*len(doc['columns'])-len(incomplete),
                incomplete=incomplete, isolated=isolated, details=details)


def terrain():
    z, anchors = priority.load_terrain()
    all_levels = model(z)
    if any(abs(all_levels[k]-h) > 1e-5 for k, h in anchors.items()):
        raise ValueError('Fixed water levels disagree')
    levels = {str(k): anchors.get(k, all_levels[k]) for k in (100, 300, 310, 320, 500, 700)}
    sources = g.ROOT/'atlas/sources.json'
    source = g.read(sources)
    transform = source['Left']['transform']
    if transform != source['Right']['transform']:
        raise ValueError('Different FMAP footprints')
    strips, curves = {}, {}
    for job, group in {JOB: 'relief', **COMPARISONS}.items():
        strip = profile233['strip'](job, z, levels, transform)
        strip['group'] = group
        strip['neighbourhoods'] = census(strip, z, levels)
        curve = series(z[np.ix_(strip['rows'], strip['columns'])], all_levels)
        for key, counts in strip['summary']['scenarios'].items():
            if curve['wet'][int(key)//10] != counts['wet']:
                raise ValueError('Scenario disagrees with model curve for '+job)
        strips[job], curves[job] = strip, curve
    doc = strips.pop(JOB)
    inputs = (priority.TERRAIN, priority.SCENARIOS, sources, profile233['PREVIOUS'], PREVIOUS, SCALE)
    doc.update(method='gtdr-cell-centres-v1', referenceRadiusKm=profile233['RADIUS_KM'],
               inputSHA256={p.relative_to(g.ROOT).as_posix(): g.digest(p.read_bytes()) for p in inputs},
               levelsM=levels, primaryGELm=310, comparisons=strips,
               scale=dict(method='volume-at-distinct-elevations-v1', stepGELm=10, strips=curves,
                          levelM=[None]+[round(h, 6) for h in all_levels.values()]),
               limits=['Zero-based GTDR centres in [west,east) and (south,north]. No radar validity mask.',
                       'Fractions count known heights without area weighting. Equality is dry.',
                       'Slider index i represents GEL 10*i metres. Zero water has no model level.',
                       'The 70 steps are not time intervals. All tied positive peak changes are listed.',
                       'Isolation requires all eight adjacent heights to be known and in the opposite '
                       'class, including neighbours beyond strip edges. Coordinates are [row,column].',
                       'Details cover isolated centres and the new strip’s switches between 300 and 320 m.',
                       'All depressions fill at one hypothetical level on present relief, regardless of '
                       'connectivity. No evidence of actual water or a former shoreline.'])
    return doc, z


def y_coord(height):
    return round(BOTTOM-(height-LOW)*(BOTTOM-TOP)/(HIGH-LOW), 2)


def position(doc, row, col):
    if row not in doc['rows'] or col not in doc['columns']:
        return dict(profileXY=None, stripXY=None)
    i, j = doc['rows'].index(row), doc['columns'].index(col)
    x = x_coord(doc['boundsDeg'], doc['lonEastDeg'][j])
    h = doc['heightsM'][i][j]
    return dict(profileXY=None if h is None else [x, y_coord(h)], stripXY=[x, ROW_Y[i]])


def attach_marks(doc, z):
    """Use only the signed B187-296 run. No imagery from the four comparison areas."""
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
            if 'followUp' not in view or not view['check']['centreValid']:
                continue
            x, y, lat, lon = visual.coordinates(window, view['observation'])
            row = math.floor(z.shape[0]*(.5-lat/180))
            col = math.floor(z.shape[1]*(1.5+lon/360)) % z.shape[1]
            cell = neighbours(z, row, col, doc['levelsM'], doc)
            code = view['sha256'][:8]
            if cell['heightM'] != view['heightM'] or code in marks:
                raise ValueError('Ambiguous GTDR cell at '+window['id'])
            inside = row in doc['rows'] and col in doc['windows'][window['id']]['columns']
            marks[code] = dict(window=window['id'], look=side, x=x, y=y, lat=lat, lonEast=lon,
                               cellCentreInWindow=inside, **cell, **position(doc, row, col))
    doc['marks'] = marks
    doc['limits'].append('Marks use their containing cells. Different lists neighbours in the opposite '
                         'class. SVG positions refer to cell centres and are null outside the strip.')


def profile(doc):
    """Use a common horizontal scale for GTDR rows, FMAP window edges and class swatches."""
    ink, faint, aqua, gold = '#edf3f4', '#b0bfc6', '#6ee6de', '#ffd097'
    colours = (gold, ink, '#d7a4fe')
    levels = doc['levelsM']
    main = str(doc['primaryGELm'])
    counts = doc['summary']['scenarios'][main]
    bounds = doc['boundsDeg']

    def x(lon):
        return x_coord(bounds, lon)

    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="620" viewBox="0 0 1200 620">',
           f'<title>Magellan GTDR · {JOB} · 17.991°–18.536° S · GEL {main} m</title>',
           '<rect width="1200" height="620" fill="#0b1218"/>',
           '<defs><circle id="p0" r="4"/><rect id="p1" x="-4" y="-4" width="8" height="8"/>',
           '<path id="p2" d="M0,-5.6L5.6,0 0,5.6 -5.6,0Z"/></defs>',
           '<g font-family="DejaVu Sans, sans-serif" font-variant-numeric="tabular-nums">']

    def text(a, b, label, colour=ink, size=20, anchor='middle', weight=400):
        out.append(f'<text x="{a:.2f}" y="{b:.2f}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{colour}">{escape(str(label))}</text>')

    def line(a, b, c, d, colour, width=1):
        out.append(f'<path d="M{a:.2f},{b:.2f}L{c:.2f},{d:.2f}" stroke="{colour}" '
                   f'stroke-width="{width}"/>')

    def point(a, b, i, scale=1):
        out.append(f'<use href="#p{i}" transform="translate({a:.2f} {b:.2f}) scale({scale})" '
                   f'fill="{colours[i]}" stroke="#0b1218" stroke-width="1"/>')

    text(24, 39, 'GTDR   /   '+JOB, ink, 25, 'start', 700)
    for i, lat in enumerate(doc['latDeg']):
        a = 525+i*244
        line(a-23, 31, a+23, 31, colours[i], 3)
        point(a, 31, i, 1.5)
        text(a+35, 39, f'{abs(lat):.3f}° S', colours[i], 22, 'start')
    line(24, 57, 1176, 57, '#283842')
    text(69, 84, 'z (m)', faint, 18, 'end')
    text(1056, 84, 'GEL (m)', faint, 18)
    text(1144, 84, 'h (m)', faint, 18)
    level = y_coord(levels[main])
    out.append(f'<rect x="{LEFT}" y="{level:.2f}" width="{RIGHT-LEFT}" '
               f'height="{BOTTOM-level:.2f}" fill="#103039"/>')
    for h in range(-1000, 5001, 1000):
        line(LEFT, y_coord(h), RIGHT, y_coord(h), '#304450')
        text(69, y_coord(h)+6, str(h).replace('-', '−'), faint, 18, 'end')
    for key, window in doc['windows'].items():
        a, b = [x(window['boundsDeg'][edge]) for edge in ('west', 'east')]
        text((a+b)/2, 84, key[-3:], ink, 20, weight=700)
        line(a, TOP, a, BOTTOM, '#405360')
        text((a+b)/2, 594, key[-3:], faint, 19)
        line(a, 564, a, 596, '#405360')
    line(RIGHT, TOP, RIGHT, BOTTOM, '#405360')
    line(RIGHT, 564, RIGHT, 596, '#405360')
    line(LEFT, level, RIGHT+15, level, aqua, 2)
    for i, gel in enumerate(reversed(levels)):
        y = level+44*(i-3)
        colour = aqua if gel == main else faint
        text(1056, y+7, gel, colour, 21, weight=700)
        text(1144, y+7, round(levels[gel]), colour, 21)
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
        point(54, b, i, 1.7)
        for lon, value in zip(doc['lonEastDeg'], row, strict=True):
            if value is not None:
                point(x(lon), y_coord(value), i)
            state = grid['classify'](value, levels[main])
            out.append(f'<rect x="{x(lon)-7.5:.2f}" y="{b-9}" width="15" height="18" '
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
