"""Transfer the two preselected V078-240 A2 pairs to the first fields of row 079.

Run offline after the numeric replay with PYTHONPATH=. from the repository root.
"""
import argparse
import runpy

from tools import survey_controls as controls, survey_directions as dr
from tools import survey_grid as grid, survey_review as review
from tools.survey import examine
from tools.survey_worker import publish_local

JOB = 'B079-000'
PLAN = grid.SURVEY/(JOB+'-plan.md')
PREDICTIONS = ('A2-117', 'A2-120')
TRANSFER = grid.SURVEY/'B078-240-transfer.json'
# Keep the original frames, distances and ±3 degree control for newly selected pairs.
local_pairs = runpy.run_path(str(grid.SURVEY/'B078-240-check.py'))['local_pairs']


def references():
    """Tie both angles and the negative rotation control to the measured left look."""
    old = grid.read(TRANSFER)
    source = review.path_for('B078-240', review.method())
    numeric = grid.read(source)
    if (old['job'] != 'B078-240' or numeric['job'] != old['job']
            or grid.ROOT/old['source'] != source or numeric['method'] != review.method()
            or not grid.identity(numeric['records']) == numeric['payload_sha256'] == old['payload_sha256']):
        raise ValueError('Different source measurements')
    row, = (r for r in numeric['records'] if r['id'] == 'V078-240')
    hit, = (h for h in row['views']['Left']['directions']['hits'] if h['field'] == 'A2')
    trials, = (p['trials'] for p in old['pairs']
               if (p['id'], p['look'], p['field']) == ('V078-240', 'Left', 'A2'))
    if hit['angles'] != [45, 117] or hit['km'] != [5.25, 4.125] or hit['joint'] != 9:
        raise ValueError('Different source pair')
    templates = {}
    for trial, delta, joint in zip(trials, (0, -3, 3), (9, 7, 9), strict=True):
        angle = 117+delta
        if (trial['delta'] != delta or trial['angles'] != [45, angle] or trial['km'] != hit['km']
                or trial['joint'] != joint or not trial['full'] or not trial['alternate']):
            raise ValueError('Different signed rotation control')
        key = f'A2-{angle}'
        templates[key] = dict(angles=trial['angles'], km=trial['km'])
        if key in PREDICTIONS:
            templates[key+'-swapped'] = dict(angles=trial['angles'], km=trial['km'][::-1])
    provenance = dict(source=old['source'], payload_sha256=old['payload_sha256'],
                      transfer=TRANSFER.relative_to(grid.ROOT).as_posix(), digest=grid.identity(old),
                      id='V078-240', look='Left', field='A2')
    return templates, provenance


def joint_summary(fields):
    """Both predictions must pass within a single field and look before pooling looks."""
    same = []
    for row in fields:
        views = {}
        for look, values in row['views'].items():
            if values is None:
                views[look] = None
                continue
            # This minimum counts the weaker score. It does not count common subcrops.
            views[look] = dict(joint=min(values[k]['joint'] for k in PREDICTIONS),
                               full=all(values[k]['full'] for k in PREDICTIONS),
                               alternate=all(values[k]['alternate'] for k in PREDICTIONS))
        same.append(dict(views={k: None if v is None else {'both': v} for k, v in views.items()}))
    summary = controls.summarise(same, 'both')
    summary['minimumJoint0to9'] = summary.pop('joint0to9')
    return summary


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
    same = joint_summary(fields)
    return dict(reference=provenance, templates=templates, layout=layout, summary=summary,
                predictions=list(PREDICTIONS), bothInSameLook=same, records=fields)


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
    print(JOB, evidence['frozen']['summary'], evidence['frozen']['bothInSameLook'])
    print('Local stable:', evidence['stable'], 'of', len(evidence['pairs']), grid.identity(evidence))
