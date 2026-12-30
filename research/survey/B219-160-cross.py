"""Exploratory cross-transfer of two A4 pairs selected after the B219-160 scan.

Run offline with PYTHONPATH=. after caching the eight FMAP windows.
Keep each angle and distance pair fixed. No new selection in target fields.
"""
import argparse
import runpy

from tools import survey, survey_controls as sc, survey_grid as g, survey_review as review
from tools.survey_worker import publish_local

JOB = 'B219-160'
OUTPUT = g.SURVEY/f'{JOB}-cross.json'
counts = runpy.run_path(str(g.SURVEY/f'{JOB}-check.py'))['counts']
PAIRS = {
    'V219-161': dict(angles=[15, 57], km=[3.45, 5.475]),
    'V219-166': dict(angles=[15, 60], km=[3.45, 5.55]),
}


def calculate():
    source = review.path_for(JOB, review.method())
    data = g.read(source)
    review.validate(data, JOB, survey.batches(survey.products()[0])[JOB], review.method())
    prior = g.read(g.SURVEY/f'{JOB}-transfer.json')
    if prior['job'] != JOB or prior['payload_sha256'] != data['payload_sha256']:
        raise ValueError('Different source for the standard field test')
    hits = {}
    for window, pair in PAIRS.items():
        origin, = (r for r in data['records'] if r['id'] == window)
        hit, = (v for v in origin['views']['Left']['directions']['hits'] if v['field'] == 'A4')
        if not pair.items() <= hit.items() or hit['joint'] != 9:
            raise ValueError('Changed source pair '+window)
        hits[window] = hit

    rows = [r for tile in sc.tiles(JOB) for r in sc.fields(tile, PAIRS)]
    left = {}
    for row, old in zip(rows, prior['records'], strict=True):
        key = row['id'], row['field']
        if (key != (old['id'], old['field']) or key in left or
                any((row['views'][k] is None) != (old['views'][k] is None) for k in g.LOOKS)):
            raise ValueError('Different standard field layout or coverage')
        if row['views']['Left'] is None or row['views']['Right'] is not None:
            raise ValueError('Expected complete left-only standard fields')
        left[key] = row['views']['Left']

    summary = {}
    for name, hit in hits.items():
        other, = (k for k in PAIRS if k != name)
        source_result = left[name, 'A4'][name]
        neighbours = {f: v[name] for (window, f), v in left.items() if window == name and f != 'A4'}
        if not sc.repeat(source_result) or neighbours != hit['neighbours']:
            raise ValueError('Fixed replay differs in '+name)
        rest_a4 = [v[name] for (window, f), v in left.items() if f == 'A4' and window not in PAIRS]
        rest_else = [v[name] for (_, f), v in left.items() if f != 'A4']
        summary[name] = dict(sourceA4=source_result, target=other, targetA4=left[other, 'A4'][name],
                             otherA4=counts(rest_a4), otherPositions=counts(rest_else),
                             allExceptTwoA4=counts(rest_a4+rest_else), all=sc.summarise(rows, name))
    return dict(job=JOB, method='exploratory-a4-cross-v1', addedAreaKm2=0, exploratory=True,
                source=source.relative_to(g.ROOT).as_posix(), payload_sha256=data['payload_sha256'],
                field='A4', look='Left', templates=PAIRS, summary=summary, records=rows,
                limits=['Pairs selected after the scan. The same A4 position may reflect a grid or edge effect.',
                        'Strict repeat requires both whole-field filters and nine overlapping subfields.',
                        'Source replay is not a new detection. Right looks unavailable. No threshold change.'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = calculate()
    if args.write:
        publish_local(result, OUTPUT)
    elif result != g.read(OUTPUT):
        raise SystemExit('Changed A4 cross-transfer')
    print(JOB, g.identity(result), result['summary'])
