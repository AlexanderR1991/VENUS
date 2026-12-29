"""Exploratory follow-up to equal distances in V078-237 A3 and A4."""
import cv2 as cv

from tools import survey_controls as sc, survey_grid as grid, survey_directions as sd
from tools.edge_trial import load_strip
from tools.pyramid_survey import CACHE
from tools.survey_review import method, path_for


JOB = 'B078-232'
WINDOW = 'V078-237'
OUTPUT = grid.SURVEY/(JOB+'-rotation.json')


def calculate():
    cv.setNumThreads(1)
    source = path_for(JOB, method())
    data = grid.read(source)
    if grid.identity(data['records']) != data['payload_sha256']:
        raise ValueError('Different source')
    row, = [r for r in data['records'] if r['id'] == WINDOW]
    hits = {h['field']: h for h in row['views']['Left']['directions']['hits']}
    if set(hits) != {'A3', 'A4'}:
        raise ValueError('Unexpected source fields')
    tile, = [t for t in sc.tiles(JOB) if t['id'] == WINDOW]
    raw = load_strip(CACHE/(WINDOW+'-Left.png'), dict(window=tile['window'], sha256=tile['Left']))
    array = sd._resize(raw, 1536)
    result = {}
    for name in ('A3','A4'):
        other = 'A3' if name == 'A4' else 'A4'
        hit = hits[name]
        if sorted(hit['km']) != [3.9, 5.475]:
            raise ValueError('Different distances')
        i = int(other[1])-1
        z = array[:384, i*384:(i+1)*384]
        if not sd._valid(z):
            raise ValueError('Incomplete target')
        trials = []
        for delta in range(0, 180, 3):
            template = dict(angles=[(a+delta) % 180 for a in hit['angles']], km=hit['km'])
            value = sd.fixed(z, template)
            trials.append(dict(delta=delta, **value))
        if {k:trials[0][k] for k in ('joint','full','alternate')} != hit['neighbours'][other]:
            raise ValueError('Original transfer changed')
        swapped = sd.fixed(z, dict(angles=hit['angles'], km=hit['km'][::-1]))
        result[name] = dict(target=other, angles=hit['angles'], km=hit['km'],
                            swapped=swapped, rotations=trials,
                            strict=[v['delta'] for v in trials if sc.repeat(v)])
    return dict(job=JOB, window=WINDOW, side='Left', exploratory=True, addedAreaKm2=0,
                review=data['payload_sha256'], records=result)


if __name__ == '__main__':
    if calculate() != grid.read(OUTPUT):
        raise SystemExit('Rotation check differs')
    print(WINDOW, 'joint rotations reproduced')
