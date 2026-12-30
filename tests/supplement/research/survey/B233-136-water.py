"""Apply the existing GTDR centre and neighbour controls to one new strip."""
import argparse
import runpy

from tools import survey_grid as g, visual_priority
from tools.survey_worker import publish_local

JOB = 'B233-136'
prior = runpy.run_path(str(g.SURVEY/'B219-160-water.py'))


def run():
    z, levels = visual_priority.load_terrain()
    doc = prior['strip'](z, {str(k):levels[k] for k in prior['GELS']}, JOB)
    prior['attach_marks'](doc, z, JOB)
    return doc


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    result = run()
    path = g.SURVEY/f'{JOB}-water.json'
    if parser.parse_args().write:
        publish_local(result, path)
    elif result != g.read(path):
        raise SystemExit('Model comparison changed')
    print(JOB,g.identity(result))
