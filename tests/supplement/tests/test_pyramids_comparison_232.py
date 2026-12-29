"""Two readings of one survey. Check provenance, transferred pairs and matched centres."""
import unittest

from tools import image_catalogue, survey_grid as grid, survey_review, visual_review


JOB = 'B078-232'


def evidence(suffix):
    return grid.read(grid.SURVEY / f'{JOB}-{suffix}.json')


class Comparison232(unittest.TestCase):
    def test_one_gallery_entry_per_image(self):
        second = evidence('second')
        first = grid.read(visual_review.path(JOB, visual_review.method()))
        self.assertEqual(second['surveyDigest'], first['surveyDigest'])
        self.assertNotEqual(second['digest'], first['digest'])
        rows = [r for r in grid.read(image_catalogue.OUTPUT)['rows'] if r['job'] == JOB]
        self.assertEqual(len(rows), 8)
        by_id = {r['id']: r for r in rows}
        for a, b in zip(first['records'], second['records'], strict=True):
            left, other = (r['views']['Left'] for r in (a, b))
            self.assertEqual(left['sha256'], other['sha256'])
            row = by_id[left['sha256'][:16]]
            self.assertEqual(row['window'], b['id'])
            self.assertEqual(row['note'], left['observation']['note'])
            self.assertEqual(row['second']['note'], other['observation']['note'])
            self.assertEqual(row['second']['source'], f'research/survey/{JOB}-second.json')
            for obs, display in ((left, row), (other, row['second'])):
                mark = obs['observation']
                point = [mark['x'], mark['y']] if mark['status'] == 'alarm' else None
                self.assertEqual(display.get('point'), point)

    def test_controls_share_the_same_images_and_blocks(self):
        first, second = evidence('offsets'), evidence('context')
        self.assertEqual(second['visual'], evidence('second')['digest'])
        self.assertEqual(first['stereo'], second['stereo'])
        self.assertEqual(set(first['records']), set(second['records']))
        self.assertEqual(second['addedAreaKm2'], 0)
        for key, row in second['records'].items():
            previous = first['records'][key]
            self.assertEqual(row['blocks'], previous['blocks'])
            self.assertNotEqual((row['x'], row['y']), (previous['x'], previous['y']))
            self.assertTrue((grid.ROOT / row['image']).is_file())
            if previous['prediction'] is None:
                self.assertIsNone(row['prediction'])
            else:
                for axis in ['dx', 'dy']:
                    self.assertEqual(previous['prediction'][axis], row['prediction'][axis])

    def test_fixed_templates_and_missing_stereo(self):
        rotation, fields = evidence('rotation'), evidence('stereo-fields')
        source = grid.read(survey_review.path_for(JOB, survey_review.method()))
        for result in (rotation, fields):
            self.assertEqual(result['addedAreaKm2'], 0)
            self.assertEqual(result['review'], source['payload_sha256'])
        row, = [r for r in source['records'] if r['id'] == rotation['window']]
        for hit in row['views']['Left']['directions']['hits']:
            result = rotation['records'][hit['field']]
            self.assertEqual(result['angles'], hit['angles'])
            self.assertEqual(result['km'], hit['km'])
            self.assertEqual([r['delta'] for r in result['rotations']], list(range(0, 180, 3)))
            fixed = dict(result['rotations'][0])
            fixed.pop('delta')
            self.assertEqual(fixed, hit['neighbours'][result['target']])
            self.assertEqual(result['swapped'], dict(joint=0, full=False, alternate=False))
        self.assertEqual(fields['byLook']['StereoLook']['missing'], 50)
        self.assertEqual(sum(r['stereo'] is not None for r in fields['records']), 14)
