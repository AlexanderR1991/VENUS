"""Exploratory contrast across the fixed V079-020 column. No realignment.

Replay with PYTHONPATH=. python research/survey/B079-016-line.py after restoring
the B079-016 FMAP cache. Both observations refer to the same Left raster.
"""
import argparse
from pathlib import Path

import numpy as np
from tools import survey, survey_grid as g, survey_review as review, visual_review as vr, visual_sheets
from tools.survey_worker import publish_local

JOB, WINDOW, SIDE = 'B079-016', 'V079-020', 'Left'


def calculate():
    rows = survey.batches(survey.products()[0])[JOB]
    source = review.path_for(JOB, review.method())
    data = g.read(source)
    review.validate(data, JOB, rows, review.method())
    row, = (r for r in rows if r['id'] == WINDOW)
    record, = (r for r in data['records'] if r['id'] == WINDOW)
    marks = []
    canonical = vr.path(JOB, vr.method())
    for path in (canonical, g.SURVEY/(JOB+'-second.json')):
        doc = g.read(path)
        vr.validate(doc, rows, data, vr.method(), verify_images=(path == canonical))
        item, = (r for r in doc['records'] if r['id'] == WINDOW)
        note = item['views'][SIDE]['observation']
        x, y, _, _ = vr.coordinates(row, note)
        marks.append(dict(source=path.relative_to(g.ROOT).as_posix(), digest=doc['digest'], x=x, y=y))
    if [(m['x'], m['y']) for m in marks] != [(388, 381), (388, 337)]:
        raise ValueError('Different blind marks')
    a = visual_sheets.grid(record, SIDE)
    if a.shape != (768, 1536) or not np.isfinite(a).all() or row['views']['Right']['valid'] != 0:
        raise ValueError('Different grid or coverage')
    # Nine first differences across ten adjacent samples. No stretch or peak selection.
    x = marks[0]['x']
    columns = dict(west=x-32, fixed=x, east=x+32)
    differences = np.abs(np.diff(a.astype(np.float64), axis=1))
    blocks = []
    for start in range(0, 768, 96):
        values = {name: round(float(differences[start:start+96, c-4:c+5].mean()), 5)
                  for name, c in columns.items()}
        blocks.append(dict(firstRow=start, lastRow=start+95, **values))
    stronger = sum(r['fixed'] > max(r['west'], r['east']) for r in blocks)
    return dict(job=JOB, window=WINDOW, look=SIDE, exploratory=True, addedAreaKm2=0,
                source=source.relative_to(g.ROOT).as_posix(), rawSHA256=record['sha256'][SIDE],
                shape=record['shape'], marks=marks, columns=columns, blocks=blocks,
                strongerThanBoth=stronger, opposite=None,
                measure='Mittelwert der absoluten DN-Differenzen der Spalten i und i+1 für i von '
                        'x−4 bis x+4 in 96 Zeilen. Koordinaten ab null im metrisch korrigierten Raster.',
                limits='Zwei Lesungen desselben Bildes. Die Bänder wurden nach der Sichtung gewählt. '
                       'Die acht Blöcke können dieselbe Spur enthalten. Der Rechtsblick fehlt. '
                       'Erhöhter Kontrast allein trennt keine Bildnaht von einer Geländekante.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = calculate()
    target = Path(__file__).with_suffix('.json')
    if args.write:
        publish_local(result, target)
    elif result != g.read(target):
        raise SystemExit('Different line comparison')
    print(g.identity(result), result['strongerThanBoth'], 'of', len(result['blocks']))
