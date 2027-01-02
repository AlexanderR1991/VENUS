"""Apply the southern V260-167 B4 shifts in the new band without fitting."""
import json

from tools import survey_directions as dirs, survey_review, visual_sheets as vs
from tools.survey_grid import LOOKS, identity, read


def review(job):
    batch = read(survey_review.path_for(job, survey_review.method()))
    assert batch['job'] == job and batch['payload_sha256'] == identity(batch['records'])
    return batch


def report():
    origin, batch = review('B260-160'), review('B259-160')
    last = origin['records'][-1]
    assert last['id'] == 'V260-167'
    hit, = [h for h in last['views']['Left']['directions']['hits'] if h['field'] == 'B4']
    assert hit['joint'] == hit['opposite']['joint'] == 9
    shift = {key:hit[key] for key in ('angles', 'km')}
    records = []
    for row in batch['records']:
        assert row['shape'][0] == 768 and abs(row['shape'][1]-1536) <= 1
        for look in LOOKS:
            raw = vs.load_strip(vs.location(row['id'], look),
                                dict(window=row['window'], sha256=row['sha256'][look]))
            grid = dirs._resize(raw, 1536)
            fields = {}
            for y in range(2):
                for x in range(4):
                    area = grid[y*384:(y+1)*384, x*384:(x+1)*384]
                    name = 'AB'[y]+str(x+1)
                    fields[name] = dirs.fixed(area, shift) if dirs._valid(area) else None
            if row['views'][look] is not None:
                assert sum(f is not None for f in fields.values()) == row['views'][look]['directions']['valid']
            records.append(dict(window=row['id'], look=look, fields=fields))
    return dict(job=batch['job'], reference='V260-167 B4 Left',
                origin=origin['payload_sha256'], source=batch['payload_sha256'],
                shifts=shift, addedAreaKm2=0, records=records)


if __name__ == '__main__':
    print(json.dumps(report(), indent=2, allow_nan=False))
