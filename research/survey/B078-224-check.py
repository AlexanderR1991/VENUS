"""B078-224-plan.md, test 2. Run offline with PYTHONPATH=. after the numeric replay."""
import argparse

from tools import survey_directions as dr, survey_grid as grid, survey_review as review
from tools.edge_trial import load_strip
from tools.pyramid_survey import CACHE
from tools.survey import examine
from tools.survey_controls import repeat
from tools.survey_worker import publish_local

JOB = 'B078-224'


def probe(field, hit):
    first, second = hit['angles']
    trials = []
    for delta in (0, -3, 3):
        pose = dict(angles=[first, (second + delta) % 180], km=hit['km'])
        trials.append(dict(delta=delta, **pose, **dr.fixed(field, pose)))
    if trials[0]['joint'] != 9:
        raise ValueError('Original pair no longer reproduces')
    return dict(field=hit['field'], trials=trials, stable=all(map(repeat, trials)))


def calculate():
    version, method = grid.version(), review.method()
    base = grid.receipt(JOB, version)
    batch = grid.read(base)
    grid.validate(batch, version)
    rows = [examine(r['standard'], r['tile'], r['refined'], r['modules'],
                    [base.relative_to(grid.ROOT).as_posix()]*3, JOB) for r in batch['records']]
    source = review.path_for(JOB, method)
    data = grid.read(source)
    review.validate(data, JOB, rows, method)
    pairs = []
    for record in data['records']:
        if record['shape'] != [768, 1536]:
            raise ValueError('Expected two rows of four BOX fields')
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
                pairs.append(dict(id=key, look=look, **probe(field, hit)))
    return dict(job=JOB, source=source.relative_to(grid.ROOT).as_posix(),
                payload_sha256=data['payload_sha256'], pairs=pairs,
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
        raise SystemExit('Angle measurements differ from the saved evidence')
    print(JOB, 'stable:', evidence['stable'], 'of', len(evidence['pairs']), grid.identity(evidence))
