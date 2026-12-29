"""Transfer the frozen V078-227 A2 pair to B078-232, without local selection."""
import cv2 as cv
import numpy as np

from tools import survey_controls as sc, survey_grid as grid, survey_stereo
from tools.survey_review import method, path_for


JOB = 'B078-232'
NAME = 'V078-227-A2'
PAIR = dict(angles=[120, 159], km=[5.7, 3.375])
OUTPUT = grid.SURVEY/(JOB+'-stereo-transfer.json')


def distribution(values):
    valid = [v for v in values if v is not None]
    counts = [sum(v['joint'] == n for v in valid) for n in range(10)]
    assert sum(counts) == len(valid)
    return dict(valid=len(valid), missing=len(values)-len(valid),
                joint0to9=counts, strict=sum(int(sc.repeat(v)) for v in valid))


def calculate():
    cv.setNumThreads(1)
    source = path_for('B078-224', method())
    reference = grid.read(source)
    target = grid.read(path_for(JOB, method()))
    for doc in (reference, target):
        if grid.identity(doc['records']) != doc['payload_sha256']:
            raise ValueError('Different source measurements')
    row, = [r for r in reference['records'] if r['id'] == 'V078-227']
    hit, = [r for r in row['views']['Left']['directions']['hits'] if r['field'] == 'A2']
    if hit['joint'] != 9 or any(hit[k] != PAIR[k] for k in PAIR):
        raise ValueError('Frozen template changed')

    tiles = list(sc.tiles(JOB))
    rows = [r for tile in tiles for r in sc.fields(tile, {NAME: PAIR})]
    if len(tiles) != 8 or len({(r['id'], r['field']) for r in rows}) != 64:
        raise ValueError('Unexpected field layout')
    summary = sc.summarise(rows, NAME)
    looks = {side: distribution([r['views'][side][NAME] if r['views'][side] else None
                                 for r in rows]) for side in grid.LOOKS}
    stereo_sha = None
    if all(r['views']['Right'] is None for r in target['records']):
        proof = grid.read(grid.SURVEY/(JOB+'-stereo.json'))
        raw = survey_stereo.stereolook(JOB, proof['window'], False)
        stereo_sha = grid.digest(raw.tobytes())
        if stereo_sha != proof['sha256'] or proof['review'] != target['payload_sha256']:
            raise ValueError('Different stereo source')
        for index, tile in enumerate(np.hsplit(raw, len(tiles))):
            fields = rows[index*8:(index+1)*8]
            probes = [dict(field=r['field'], **PAIR) for r in fields]
            for field, test in zip(fields, survey_stereo.fixed_directions(tile, probes), strict=True):
                if field['field'] != test['field'] or field['id'] != proof['records'][index]['id']:
                    raise ValueError('Field identity changed')
                field['stereo'] = test['stereo']
        looks['StereoLook'] = distribution([r['stereo'] for r in rows])
    return dict(job=JOB, source=source.relative_to(grid.ROOT).as_posix(),
                reference=reference['payload_sha256'], review=target['payload_sha256'],
                template=NAME, look='Left', pair=PAIR, stereo=stereo_sha,
                addedAreaKm2=0, regular=summary, byLook=looks, records=rows)


if __name__ == '__main__':
    if calculate() != grid.read(OUTPUT):
        raise SystemExit('Fixed transfer differs')
    print(JOB, NAME, 'reproduced')
