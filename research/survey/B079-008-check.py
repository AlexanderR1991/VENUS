"""Transfer the two preselected pairs, trading only their first lag (74 vs 75 px).

Run offline after the numeric replay with PYTHONPATH=. from the repository root.
"""
import argparse
import runpy

from tools import survey, survey_controls as controls, survey_grid as grid, survey_review as review
from tools.survey_directions import N
from tools.survey_worker import publish_local

JOB = 'B079-008'
PLAN = grid.SURVEY/(JOB+'-plan.md')
TRANSFER = grid.SURVEY/'B079-000-transfer.json'
# Keep the signed ±3° controls for newly selected local pairs identical to the last strip.
local_pairs = runpy.run_path(str(grid.SURVEY/'B078-240-check.py'))['local_pairs']
PREDICTIONS = {
    'V079-005-A2': ([123, 171], 5.550, 5.625),
    'V079-007-A1': ([75, 39], 5.625, 5.550),
}


def references():
    """Verify both left-look source pairs against the numeric and local control receipts."""
    prior = grid.read(TRANSFER)
    source = review.path_for('B079-000', review.method())
    numeric = grid.read(source)
    if (prior['job'] != 'B079-000' or numeric['job'] != prior['job']
            or grid.ROOT/prior['source'] != source or numeric['method'] != review.method()
            or not grid.identity(numeric['records']) == numeric['payload_sha256'] == prior['payload_sha256']):
        raise ValueError('Different source measurements')
    templates = {}
    for key, (angles, first, swapped) in PREDICTIONS.items():
        window, field = key.rsplit('-', 1)
        record, = (r for r in numeric['records'] if r['id'] == window)
        hit, = (h for h in record['views']['Left']['directions']['hits'] if h['field'] == field)
        trial, = (t for pair in prior['pairs'] if (pair['id'], pair['look'], pair['field'])
                  == (window, 'Left', field) for t in pair['trials'] if t['delta'] == 0)
        if (hit['angles'] != angles or hit['km'] != [first, 4.050] or hit['joint'] != 9
                or trial['angles'] != angles or trial['km'] != hit['km'] or not controls.repeat(trial)):
            raise ValueError(f'Original left pair changed in {key}')
        templates[key] = dict(angles=angles, km=hit['km'])
        templates[key+'-swapped'] = dict(angles=angles, km=[swapped, hit['km'][1]])
    return templates, dict(source=prior['source'], payload_sha256=prior['payload_sha256'], look='Left',
                           transfer=TRANSFER.relative_to(grid.ROOT).as_posix(), digest=grid.identity(prior))


def contrast(fields, key):
    """Count changes within a field and look. Missing views never count as failures."""
    pairs = [(v[key], v[key+'-swapped']) for row in fields
             for v in row['views'].values() if v is not None]
    counts = dict(validViews=len(pairs), jointChanged=0, fullChanged=0, alternateChanged=0,
                  eitherFilterChanged=0, originalOnly=0, swappedOnly=0, both=0, neither=0)
    for original, swapped in pairs:
        full = original['full'] != swapped['full']
        alternate = original['alternate'] != swapped['alternate']
        counts['jointChanged'] += original['joint'] != swapped['joint']
        counts['fullChanged'] += full
        counts['alternateChanged'] += alternate
        counts['eitherFilterChanged'] += full or alternate
        a, b = controls.repeat(original), controls.repeat(swapped)
        if a:
            counts['both' if b else 'originalOnly'] += 1
        else:
            counts['swappedOnly' if b else 'neither'] += 1
    return counts


def fixed_transfer(tiles, records):
    templates, provenance = references()
    fields = []
    for tile, record in zip(tiles, records, strict=True):
        block = list(controls.fields(tile, templates))
        if (tile['id'] != record['id'] or len(block) != 8
                or controls.field_width(tile) != 4*N):
            raise ValueError('Different field layout')
        for look, view in record['views'].items():
            valid = sum(f['views'][look] is not None for f in block)
            if (valid != (view['directions']['valid'] if view else 0)
                    or (view and len(block) != view['directions']['fields'])):
                raise ValueError(f"Different field coverage in {record['id']} {look}")
        fields.extend(block)
    if len(fields) != 64:
        raise ValueError('Expected 64 fields')
    return dict(reference=provenance, templates=templates,
                summary={k: controls.summarise(fields, k) for k in templates},
                contrasts={k: contrast(fields, k) for k in PREDICTIONS}, records=fields)


def calculate():
    method = review.method()
    source = review.path_for(JOB, method)
    data = grid.read(source)
    review.validate(data, JOB, survey.batches(survey.products()[0])[JOB], method)
    frozen = fixed_transfer(controls.tiles(JOB), data['records'])
    pairs = list(local_pairs(data['records']))
    return dict(job=JOB, source=source.relative_to(grid.ROOT).as_posix(),
                payload_sha256=data['payload_sha256'], plan=grid.digest(PLAN.read_bytes()),
                frozen=frozen, pairs=pairs, stable=sum(p['stable'] for p in pairs), addedAreaKm2=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='Create a new receipt instead of comparing.')
    output = grid.SURVEY/f'{JOB}-transfer.json'
    write = parser.parse_args().write
    evidence = calculate()
    if write:
        publish_local(evidence, output)
    elif grid.read(output) != evidence:
        raise SystemExit('Measurements differ from the saved evidence')
    print(JOB, evidence['frozen']['summary'], evidence['frozen']['contrasts'])
    print('Local stable:', evidence['stable'], 'of', len(evidence['pairs']), grid.identity(evidence))
