"""Compare fixed coordinates with translations inferred from external blocks."""
import json
import runpy

from tools.survey_grid import ROOT

JOB = 'B036-056'
prior = runpy.run_path(str(ROOT / 'research/survey/B192-104-alignment.py'))


def direction(step):
    x, y = step
    return 'vertical' if x == 0 else 'horizontal' if y == 0 else 'diagonal'


def report():
    prior['self_test']()
    survey = prior['report'](JOB)
    groups = {}
    for look, summary in survey['summary'].items():
        groups[look] = {}
        for axis in ('horizontal', 'vertical', 'diagonal'):
            rows = [r for r in survey['rows'] if r['look'] == look and direction(r['step']) == axis]
            groups[look][axis] = prior['summary'](rows)
        assert sum(g['matched']['rows'] for g in groups[look].values()) == summary['matched']['rows']
    # The frozen report lists the source side when the target is missing.
    missing = [[window, 'Right' if side == 'Left' else 'Left'] for window, side in survey['missing']]
    return dict(survey=survey, directions=groups, addedAreaKm2=0, missingOppositeViews=missing,
                fourthOrder=['fixed', 'minusHalf', 'plusHalf'],
                blockColumns=['centreDx', 'centreDy', 'shiftX', 'shiftY'])


if __name__ == '__main__':
    print(json.dumps(report(), separators=(',', ':'), allow_nan=False))
