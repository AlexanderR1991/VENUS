"""Cross-row height differences. Secondary description of the same GTDR cells."""
import argparse
import math
import numpy as np
from tools import survey_grid as g, visual_priority
from tools.scan_progress import RADIUS_KM
from tools.survey_worker import publish_local

JOB = 'B187-296'
SOURCE = g.SURVEY/f'{JOB}-water.json'
TARGET = g.SURVEY/f'{JOB}-profile.json'


def compare(doc, z):
    if doc['job'] != JOB or doc['addedAreaKm2'] != 0:
        raise ValueError('Different source')
    cols, rows = doc['columns'], doc['rows']
    heights = z[np.ix_(rows, cols)].astype(int)
    if (heights.shape != (3,52) or np.any(heights == -32768) or
            heights.tolist() != doc['heightsM'] or rows != [614, 615, 616]
            or cols != list(range(1934,1986))):
        raise ValueError('Incomplete or unexpected height profile')
    level = doc['levelsM']['310']
    labels = [key for key, w in doc['windows'].items() for _ in w['columns']]
    if [c for w in doc['windows'].values() for c in w['columns']] != cols:
        raise ValueError('Mismatched intervals')
    span = math.radians(2*180/len(z))*RADIUS_KM
    readings = []
    for col, key, h in zip(cols, labels, heights.T, strict=True):
        readings.append(dict(column=col, window=key, eastDeg=round((col+.5)*360/z.shape[1]-180,8),
                             heightsM=h.tolist(), spreadM=int(h.max()-h.min()),
                             below310=(h<level).tolist()))
    def widest(items):
        return max(items, key=lambda a:a['spreadM'])['column']
    wet = (heights < level).sum(axis=0)
    return dict(job=JOB, exploratory=True, source=SOURCE.relative_to(g.ROOT).as_posix(),
                sourceSHA256=g.digest(SOURCE.read_bytes()), addedAreaKm2=0, rows=rows,
                northSouthKm=round(span,6), heightsRangeM=int(np.ptp(heights)),
                maxSpreadColumn=widest(readings), wetCellsByRow=(heights < level).sum(axis=1).tolist(),
                columnsByWetCount=np.bincount(wet, minlength=4).tolist(),
                maxByWindow={key:widest(r for r in readings if r['window']==key) for key in doc['windows']},
                columns=readings,
                limits=['First westernmost maximum within each window. One entry per longitude.',
                        'GTDR centres only. This is not a slope measurement or radar-derived object height.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    evidence = compare(g.read(SOURCE), visual_priority.load_terrain()[0])
    if args.write:
        publish_local(evidence, TARGET)
    elif g.read(TARGET) != evidence:
        raise SystemExit('Changed elevation profile')
    print(JOB, g.identity(evidence))
