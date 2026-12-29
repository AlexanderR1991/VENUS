"""B078-240. Fixed transfers and local angle controls up to the FMAP edge.

Run offline after the numeric replay with PYTHONPATH=. from the repository root.
"""
import argparse

from tools import survey_controls as controls, survey_directions as dr
from tools import survey_grid as grid, survey_review as review
from tools.edge_trial import load_strip
from tools.pyramid_survey import CACHE
from tools.survey import examine
from tools.survey_worker import publish_local

JOB = 'B078-240'
PLAN = grid.SURVEY/(JOB+'-plan.md')
ORIGINAL = ('V078-237-A3', 'V078-237-A4')


def references():
    """Verify every angle and distance against the recorded left look."""
    templates, sources = {}, {}
    for lesson_id, field, angles, km in (
        ('024-angle-227', 'A2', [120, 159], [5.7, 3.375]),
        ('031-rotation-237', 'A3', [57, 153], [5.475, 3.9]),
        ('031-rotation-237', 'A4', [81, 15], [3.9, 5.475]),
    ):
        lesson = grid.read(review.DIR/'lessons'/(lesson_id+'.json'))
        source = grid.read(grid.ROOT/lesson['source'])
        checksum = grid.identity(source['records'])
        if checksum != source['payload_sha256']:
            raise ValueError('Reference measurements changed')
        sources[lesson_id] = dict(source=lesson['source'], payload_sha256=checksum)
        row, = (r for r in source['records'] if r['id'] == lesson['window'])
        hit, = (h for h in row['views']['Left']['directions']['hits'] if h['field'] == field)
        if hit['joint'] != 9 or hit['angles'] != angles or hit['km'] != km:
            raise ValueError('Frozen template changed')
        name = row['id']+'-'+field
        templates[name] = dict(angles=angles, km=km)
        if name in ORIGINAL:
            templates[name+'-swapped'] = dict(angles=angles, km=km[::-1])
    return templates, sources


def fixed_transfer(batch, records):
    templates, sources = references()
    fields, layout = [], []
    for row, record in zip(batch['records'], records, strict=True):
        tile = row['tile']
        width = controls.field_width(tile)
        block = list(controls.fields(tile, templates))
        layout.append(dict(id=tile['id'], width=width, fields=len(block), remainder=width % dr.N))
        for look, view in record['views'].items():
            valid = sum(f['views'][look] is not None for f in block)
            if (valid != (view['directions']['valid'] if view else 0)
                    or (view and len(block) != view['directions']['fields'])):
                raise ValueError(f"Different field coverage in {record['id']} {look}")
        fields.extend(block)
    if len(fields) != 66 or [r['width'] for r in layout] != [1536]*7+[2108]:
        raise ValueError('Expected 56 regular and 10 terminal fields')
    summary = {k: controls.summarise(fields, k) for k in templates}
    return dict(sources=sources, templates=templates, layout=layout, summary=summary,
                predictionPassed=any(summary[k]['strictViews'] for k in ORIGINAL), records=fields)


def probe(field, hit):
    """Same signed angle perturbations and pass rule as B078-232."""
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
            image = dr._resize(raw, controls.field_width(record))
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
                payload_sha256=data['payload_sha256'], plan=grid.digest(PLAN.read_bytes()),
                frozen=frozen, pairs=pairs, stable=sum(p['stable'] for p in pairs), addedAreaKm2=0)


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
    print(JOB, evidence['frozen']['summary'])
    print('Local stable:', evidence['stable'], 'of', len(evidence['pairs']), grid.identity(evidence))
