"""Test the effect of exchanging only the first distance from lesson 039."""
import argparse
import runpy

from tools import survey_controls as controls, survey_directions as dr
from tools import survey_grid as grid, survey_review as review
from tools.survey import examine
from tools.survey_worker import publish_local

JOB = 'B079-008'
PLAN = grid.SURVEY/(JOB+'-plan.md')
SOURCE = 'B079-000'
PREDICTIONS = (
    ('V079-005', 'A2', [123, 171], [5.55, 4.05]),
    ('V079-007', 'A1', [75, 39], [5.625, 4.05]),
)
local_pairs = runpy.run_path(str(grid.SURVEY/'B078-240-check.py'))['local_pairs']


def references():
    path = review.path_for(SOURCE, review.method())
    doc = grid.read(path)
    if (doc['job'] != SOURCE or doc['method'] != review.method()
            or grid.identity(doc['records']) != doc['payload_sha256']):
        raise ValueError('Different source measurements')
    templates = {}
    for i, (window, field, angles, km) in enumerate(PREDICTIONS):
        row, = (r for r in doc['records'] if r['id'] == window)
        hit, = (h for h in row['views']['Left']['directions']['hits'] if h['field'] == field)
        if hit['angles'] != angles or hit['km'] != km or hit['joint'] != 9:
            raise ValueError('Different source pair')
        code = window+'-'+field
        templates[code] = dict(angles=angles, km=km)
        templates[code+'-swap'] = dict(angles=angles, km=[PREDICTIONS[1-i][3][0], km[1]])
    return templates, dict(source=path.relative_to(grid.ROOT).as_posix(),
                           payload_sha256=doc['payload_sha256'], look='Left')


def changes(fields, key):
    """Match within each field and look. Missing views never count as a failed test."""
    counts = dict(neither=0, originalOnly=0, swapOnly=0, both=0)
    shifts = [0]*19
    missing = 0
    for field in fields:
        for view in field['views'].values():
            if view is None:
                missing += 1
                continue
            original, swap = view[key], view[key+'-swap']
            index = int(controls.repeat(original)) + 2*int(controls.repeat(swap))
            counts[('neither','originalOnly','swapOnly','both')[index]] += 1
            shifts[swap['joint']-original['joint']+9] += 1
    return dict(strict=counts, missing=missing, swapMinusOriginalFromMinus9To9=shifts)


def fixed_transfer(batch, records):
    templates, provenance = references()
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
    if len(layout) != 8 or any(r['width'] != 1536 or r['fields'] != 8 for r in layout):
        raise ValueError('Expected eight windows with two rows of four 384-pixel fields')
    summary = {k: controls.summarise(fields, k) for k in templates}
    paired = {key: changes(fields, key) for key in templates if not key.endswith('-swap')}
    return dict(reference=provenance, templates=templates, layout=layout, summary=summary,
                paired=paired, records=fields)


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
    print(JOB, evidence['frozen']['summary'], evidence['frozen']['paired'])
    print('Local stable:', evidence['stable'], 'of', len(evidence['pairs']), grid.identity(evidence))
