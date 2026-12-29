"""B078-232. Frozen transfer first, then a separate sensitivity test of local pairs.

Run offline after the numeric replay with PYTHONPATH=. from the repository root.
"""
import argparse

from tools import survey_controls as controls, survey_directions as dr
from tools import survey_grid as grid, survey_review as review
from tools.edge_trial import load_strip
from tools.pyramid_survey import CACHE
from tools.survey import examine
from tools.survey_worker import publish_local

JOB = 'B078-232'
LESSON = 'research/review/lessons/024-angle-227.json'
NAME = 'V078-227-A2'
POSE = dict(angles=[120, 159], km=[5.7, 3.375])


def fixed_transfer(batch, records):
    """The pose from lesson 024 is never estimated from the target images."""
    lesson = grid.read(grid.ROOT/LESSON)
    previous = grid.read(grid.ROOT/lesson['source'])
    if grid.identity(previous['records']) != previous['payload_sha256']:
        raise ValueError('Reference measurements changed')
    ref, = (r for r in previous['records'] if r['id'] == 'V078-227')
    hit, = (h for h in ref['views']['Left']['directions']['hits'] if h['field'] == 'A2')
    if hit['joint'] != 9 or any(hit[k] != v for k, v in POSE.items()):
        raise ValueError('Reference differs from the frozen pair')
    fields = []
    for row, record in zip(batch['records'], records, strict=True):
        if record['shape'] != [768, 1536]:
            raise ValueError('Expected two rows of four BOX fields')
        block = list(controls.fields(row['tile'], {NAME: POSE}))
        for look, view in record['views'].items():
            expected = view['directions']['valid'] if view else 0
            if sum(f['views'][look] is not None for f in block) != expected:
                raise ValueError(f"Different field coverage in {record['id']} {look}")
        fields.extend(block)
    return dict(lesson=LESSON, reference=lesson['source'], payload_sha256=previous['payload_sha256'],
                template=dict(id=NAME, look='Left', **POSE),
                summary=controls.summarise(fields, NAME), records=fields)


def probe(field, hit):
    """Same signed angle perturbations and pass rule as B078-224."""
    first, second = hit['angles']
    trials = []
    for delta in (0, -3, 3):
        pose = dict(angles=[first, (second + delta) % 180], km=hit['km'])
        trials.append(dict(delta=delta, **pose, **dr.fixed(field, pose)))
    if trials[0]['joint'] != 9:
        raise ValueError('Original pair no longer reproduces')
    return dict(field=hit['field'], trials=trials, stable=all(map(controls.repeat, trials)))


def local_pairs(records):
    for record in records:
        key = record['id']
        for look in grid.LOOKS:
            view = record['views'][look]
            if not view or not view['directions']['hits']:
                continue
            meta = dict(window=record['window'], sha256=record['sha256'][look])
            raw = load_strip(CACHE/f'{key}-{look}.png', meta)
            image = dr._resize(raw, 1536)
            for hit in view['directions']['hits']:
                name = hit['field']
                x, y = (int(name[1:])-1)*dr.N, (ord(name[0])-65)*dr.N
                field = image[y:y+dr.N, x:x+dr.N]
                if field.shape != (dr.N, dr.N) or not dr._valid(field):
                    raise ValueError(f'Invalid source field {key} {look} {name}')
                yield dict(id=key, look=look, **probe(field, hit))


def calculate():
    version, method = grid.version(), review.method()
    base = grid.receipt(JOB, version)
    batch = grid.read(base)
    grid.validate(batch, version)
    if batch['job'] != JOB:
        raise ValueError('Wrong batch')
    rows = [examine(r['standard'], r['tile'], r['refined'], r['modules'],
                    [base.relative_to(grid.ROOT).as_posix()]*3, JOB) for r in batch['records']]
    source = review.path_for(JOB, method)
    data = grid.read(source)
    review.validate(data, JOB, rows, method)
    frozen = fixed_transfer(batch, data['records'])
    pairs = list(local_pairs(data['records']))
    return dict(job=JOB, source=source.relative_to(grid.ROOT).as_posix(),
                payload_sha256=data['payload_sha256'], frozen=frozen, pairs=pairs,
                stable=sum(p['stable'] for p in pairs), addedAreaKm2=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Create a new receipt instead of comparing.')
    result = parser.parse_args()
    output = grid.SURVEY/f'{JOB}-transfer.json'
    evidence = calculate()
    if result.write:
        publish_local(evidence, output)
    elif grid.read(output) != evidence:
        raise SystemExit('Measurements differ from the saved evidence')
    print(JOB, NAME, evidence['frozen']['summary'])
    print('Local stable:', evidence['stable'], 'of', len(evidence['pairs']), grid.identity(evidence))
