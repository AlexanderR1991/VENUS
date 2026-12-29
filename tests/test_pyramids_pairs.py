"""Both looks must support the same geometry. Missing data never count against it."""
import unittest
import numpy as np

from tools.edge_trial import bounds, read_json
from tools.pyramid_layers import measure
from tools.pyramid_pairs import FOLDER, FixedLook, direction


def fixture():
    y, x = np.indices((192, 256))
    a, b = x-120, y-88
    faces = np.sign(abs(a)-abs(b))*(np.maximum(abs(a), abs(b)) <= 32)
    return (120 + 52*faces).astype('f')


class DualViewTest(unittest.TestCase):
    def test_reverse_contrast_and_displacement(self):
        image = fixture()
        tile = bounds([353319, 61573, 332, 192])
        yes = direction(image, 255-image, tile)
        no = direction(image, np.roll(image, 40, axis=1), tile)
        self.assertTrue(yes['counts']['paired']['passed'])
        self.assertGreater(yes['counts']['paired']['best']['score'], .85)
        self.assertTrue(yes['hits'])
        self.assertEqual(no['counts']['paired']['passed'], 0)
        self.assertEqual(yes['counts']['pyramid'], dict(
            no['counts']['pyramid'], best=yes['counts']['pyramid']['best']))
        with self.assertRaises(ValueError):
            direction(image, image[1:], tile)

    def test_hole_and_full_precision_comparison(self):
        image = fixture()
        poses = [(120., 88., 64., 0.), (201., 86., 22., 14.)]
        batch = [p+('interior',) for p in poses]
        primary = measure(image, poses)
        other = image.copy()
        other[88, 125] = np.nan
        test = FixedLook(other)
        test(batch, primary)
        self.assertEqual((test.tested, test.missing, test.passed), (1, 1, 0))
        self.assertEqual(test.best['x'], 201.)
        test = FixedLook(np.full_like(image, np.nan))
        test(batch, primary)
        self.assertIsNone(test.best)
        self.assertEqual((test.tested, test.missing), (0, 2))

    def test_weaker_look_before_primary_selection(self):
        first = fixture()
        second = np.roll(first, 76, axis=1)
        batch = [(120., 88., 64., 0., 'outline'), (196., 88., 54., 0., 'interior')]
        primary = np.array([[.97]*5, [.55]*5])
        test = FixedLook(second)
        test(batch, primary)
        self.assertEqual(test.best['x'], 196.)
        self.assertEqual(test.best['score'], .55)
        self.assertEqual(test.passed, 0)

    def test_reports(self):
        seen = {s['id'] for s in read_json(FOLDER.parent/'layers/run.json')['scenes']}
        for group, n in [('tellus', 24), ('artemis', 32), ('nasa', 9),
                         ('north10', 16), ('equator', 16), ('north20', 16),
                         ('south25', 16), ('north50', 16), ('south45', 16)]:
            records = read_json(FOLDER/(group+'-run.json'))['records']
            tiles = read_json(FOLDER/(group+'.json'))
            self.assertEqual(len(records), n)
            for meta, rec in zip(tiles, records, strict=True):
                self.assertEqual(meta['id'], rec['id'])
                self.assertNotIn(rec['id'], seen)
                seen.add(rec['id'])
                if group == 'nasa':
                    self.assertEqual(rec['shape'], meta['size'][::-1])
                    continue
                self.assertNotEqual(meta['Left'], meta['Right'])
                for side in ['Left', 'Right']:
                    row = rec[side]['counts']
                    self.assertLessEqual(rec['shared_pixels'], row['valid'])
                    test = row['paired']
                    self.assertEqual(test['tested']+test['missing'], row['pyramid']['tested'])
                    self.assertEqual(test['best'] is None, test['tested'] == 0)
                    if test['best']:
                        p = test['best']
                        self.assertEqual(p['score'], min(p['primary']['score'], p['opposite']['score']))
                        self.assertEqual(test['passed'] > 0, p['score'] >= .65)


if __name__ == '__main__':
    unittest.main()
