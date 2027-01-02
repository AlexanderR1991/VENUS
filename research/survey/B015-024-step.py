"""Exploratory row comparison in V015-028. Run from the repo with PYTHONPATH=."""
import argparse
import base64
import io
import json

import numpy as np
from tools import survey_review, visual_sheets as vs
from tools.survey_grid import read

JOB = 'B015-024'
ROWS = (519, 609, 621)
BOXES = ((1084, 1224), (1224, 1364), (1364, 1504), (1280, 1350))


def match(a, y, box, ratio=1.0):
    """Compare upper DN profile to the next row. Positive dx moves right."""
    x0, x1 = [round(x*ratio) for x in box]
    limit = round(20*ratio)
    assert 0 < y < len(a) and x0 >= limit and x1 + limit <= a.shape[1]
    values = a[y-1, x0:x1].astype(float)
    band = a[y, x0-limit:x1+limit].astype(float)
    if not (np.all(np.isfinite(values)) and np.all(np.isfinite(band))):
        raise ValueError('Missing data')
    scores = [np.corrcoef(values, band[i:i+len(values)])[0, 1]
              for i in range(2*limit + 1)]
    if not np.all(np.isfinite(scores)):
        raise ValueError('Constant profile')
    ix = int(np.argmax(scores))
    return dict(dx=ix-limit, fixed=round(float(scores[limit]), 5),
                best=round(float(scores[ix]), 5))


def compare(raw, a):
    if (raw == 0).any() or not np.isfinite(a).all():
        raise ValueError('Expected complete left view')
    ratio = raw.shape[1]/a.shape[1]
    delta = np.mean(np.abs(np.diff(a[:, 1224:1364].astype(float), axis=0)), axis=1)
    records = []
    for y in ROWS:
        item = dict(lowerRow=y, rank=1+int(np.sum(delta > delta[y-1])),
                    meanAbsoluteDN=round(float(delta[y-1]), 5))
        item['metric'] = [match(a, y, box) for box in BOXES]
        item['beforeResampling'] = [match(raw, y, box, ratio) for box in BOXES]
        item['aboveBelow'] = [match(a, y+offset, BOXES[1]) for offset in (-1, 1)]
        records.append(item)
    centres = {}
    for threshold in (150, 160, 170, 180):
        groups = [np.flatnonzero(a[y, 1280:1350] > threshold)+1280 for y in (518, 519)]
        if any(len(g) == 0 or np.any(np.diff(g) != 1) for g in groups):
            raise ValueError('No single bright interval')
        centres[threshold] = [[int(g[0]), int(g[-1]), float(g.mean())] for g in groups]
    return dict(metricWidth=a.shape[1], originalWidth=raw.shape[1],
                medianMeanAbsoluteDN=round(float(np.median(delta)), 5),
                intervalsInclusiveAndCentre=centres, comparisons=records)


def figure(a):
    # Both panels use the same display stretch. Nearest-neighbour zoom only.
    image = vs.overview(a[369:669, 1171:1471], 1)
    buf = io.BytesIO()
    image.save(buf, format='PNG')
    uri = 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()
    labels = ''.join(
        f'<path d="M473 {6*(y-485)+70}h16 M889 {6*(y-485)+70}h16" stroke="#ffbf54" stroke-width="2"/>'
        f'<text x="916" y="{6*(y-485)+76}" fill="#ffcf86">{y}</text>'
        for y in ROWS)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="980" height="988" viewBox="0 0 980 988">
<title>Magellan FMAP · V015-028 · drei Stufen im Linksblick</title>
<rect width="980" height="988" fill="#101922"/>
<defs><image id="left" width="300" height="300" href="{uri}"/></defs>
<g fill="#e0eaf4" font-family="sans-serif" font-size="18">
<text x="30" y="43">V015-028  ·  22,5 km</text>
<text x="489" y="43">Ausschnitt  ·  4×</text>
<use href="#left" transform="translate(30 70) scale(1.5)"/>
<rect x="193.5" y="244" width="100.5" height="222" fill="none" stroke="#ffbf54" stroke-width="1.5"/>
<svg x="489" y="70" width="402" height="888" viewBox="109 116 67 148" overflow="hidden">
<use href="#left" style="image-rendering:pixelated"/>
</svg>
{labels}
<text x="30" y="581" fill="#ffcf86">Versatz der hellen Spur</text>
<text x="30" y="620">Die Markierungen rechts zeigen die</text>
<text x="30" y="648">jeweils erste Zeile nach einer Stufe.</text>
<text x="30" y="706">Der Bildausschnitt zeigt dasselbe</text>
<text x="30" y="734">Radarmosaik mit gleichem Kontrast.</text>
<text x="30" y="792">Eine zweite Blickrichtung fehlt.</text>
<path d="M30 899h100" stroke="white" stroke-width="4"/>
<text x="30" y="935">5 km im linken Bild</text>
</g></svg>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--svg', action='store_true')
    record = read(survey_review.path_for(JOB, survey_review.method()))['records'][4]
    assert record['id'] == 'V015-028'
    digest = record['sha256']['Left']
    raw = vs.load_strip(vs.location(record['id'], 'Left'),
                        dict(window=record['window'], sha256=digest))
    a = vs.square_pixels(raw, record['shape'][1])
    if parser.parse_args().svg:
        print(figure(a), end='')
        return
    result = dict(job=JOB, window=record['id'], look='Left', sha256=digest, addedAreaKm2=0,
                  selection='Exploratory after viewing. Three steps on one bright trace.',
                  boxesHalfOpen=BOXES, metricSampleM=75, maxShiftMetricPx=20,
                  conventions='Zero-based. Rank across 767 transitions in box 2. '
                              'dx in each grid. Above and below use box 2. '
                              'Intervals in box 4 for rows 518 and 519. No ground motion inferred.',
                  **compare(raw, a))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
