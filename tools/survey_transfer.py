"""Spatial controls for stable direction pairs. Do not select a new lag at the control."""
from tools.edge_trial import load_strip
from tools.survey_directions import N, fixed, _resize, _valid
from tools.survey_grid import LOOKS
from tools.survey_measure import location, measure


def neighbours(row, views):
    h, w = row['shape']
    width = 1536 if abs(w-1536) <= 1 else w
    for look in LOOKS:
        v = views[look]
        if not v or not v['directions']['hits']:
            continue
        meta = dict(window=row['window'], sha256=row['views'][look]['sha256'])
        grid = _resize(load_strip(location(row['id'], look), meta), width)
        for hit in v['directions']['hits']:
            controls = {}
            for y in range(0, h-N+1, N):
                for x in range(0, width-N+1, N):
                    field = chr(65+y//N)+str(1+x//N)
                    if hit['field'] == field:
                        continue
                    area = grid[y:y+N, x:x+N]
                    controls[field] = fixed(area, hit) if _valid(area) else None
            hit['neighbours'] = controls
    return views


def scan(row):
    return neighbours(row, measure(row))
