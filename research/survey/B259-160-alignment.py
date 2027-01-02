"""Compare fixed coordinates with translations inferred from external blocks."""
import json
import runpy

from tools.survey_grid import ROOT

JOB = 'B259-160'
prior = runpy.run_path(str(ROOT / 'research/survey/B192-104-alignment.py'))


def direction(step):
    x, y = step
    return 'vertical' if x == 0 else 'horizontal' if y == 0 else 'diagonal'


def side_counts(rows, key):
    """Count sides with two or more near hits on identical transfer footprints."""
    hits = [side for r in rows if r['fixed'] and r['adjusted'] for side in r[key]['fourth']]
    occupied = [sum(side[j] >= 2 for side in hits) for j in range(3)]
    full = [sum(side[j] == 4 for side in hits) for j in range(3)]
    return dict(sides=len(hits), atLeastTwo=occupied, full=full,
                beatsBoth=occupied[0] > max(occupied[1:]) if hits else None)


def report():
    prior['self_test']()
    survey = prior['report'](JOB)
    groups, occupancy = {}, {}
    for look, summary in survey['summary'].items():
        part = [r for r in survey['rows'] if r['look'] == look]
        occupancy[look] = {k: side_counts(part, k) for k in ('fixed', 'adjusted')}
        assert occupancy[look]['fixed']['sides'] == 2*summary['matched']['rows']
        groups[look] = {}
        for axis in ('horizontal', 'vertical', 'diagonal'):
            rows = [r for r in survey['rows'] if r['look'] == look and direction(r['step']) == axis]
            groups[look][axis] = prior['summary'](rows)
        assert sum(g['matched']['rows'] for g in groups[look].values()) == summary['matched']['rows']
    # The frozen report lists the source side when the target is missing.
    missing = [[window, 'Right' if side == 'Left' else 'Left'] for window, side in survey['missing']]
    return dict(survey=survey, directions=groups, matchedSides=occupancy,
                addedAreaKm2=0, missingOppositeViews=missing,
                fourthOrder=['fixed', 'minusHalf', 'plusHalf'],
                blockColumns=['centreDx', 'centreDy', 'shiftX', 'shiftY'])


if __name__ == '__main__':
    print(json.dumps(report(), separators=(',', ':'), allow_nan=False))
