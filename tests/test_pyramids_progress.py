"""Surface coverage counts a mapped location once, independent of detections."""
import json
from pathlib import Path
import tempfile
import unittest

from tools.scan_progress import footprints, register, summary, THRESHOLDS


def counts(n):
    return dict(pixels=100, valid=n, pyramid=dict(tested=2), grid=dict(proposals=0))


class CoverageTests(unittest.TestCase):
    def test_paired_union_and_shared_mask(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p/'strip.json').write_text(json.dumps([dict(id='A', window=[1, 2, 12, 10])]))
            row = dict(id='A', shape=[10, 10], shared_pixels=45,
                       Left=dict(counts=counts(80)), Right=dict(counts=counts(60)))
            result = footprints(p/'strip-run.json', dict(records=[row]))
            self.assertEqual(list(result), [((1, 2, 12, 10), 100, 95)])
            row['shared_pixels'] = 35
            with self.assertRaises(ValueError):
                list(footprints(p/'strip-run.json', dict(records=[row])))

    def test_mapped_only_repeats_and_voids(self):
        row = dict(counts=counts(84), shape=[10, 10], window=[0, 0, 10, 10])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root/'research/layers/run.json'
            path.parent.mkdir(parents=True)
            data = dict(thresholds=THRESHOLDS, scenes=[
                row, dict(row, counts=counts(80)), dict(row, window=None),
                dict(row, counts=counts(0), window=[10, 0, 10, 10])])
            path.write_text(json.dumps(data))
            result = summary(root)
            self.assertEqual((result['windows'], result['validPixels']), (1, 84))
            data['thresholds'] = dict(pyramid=.5, grid=.65)
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                summary(root)

    def test_partial_overlap_requires_a_mask_but_edges_can_touch(self):
        areas = {}
        register(areas, (0, 0, 10, 10), 100, 91)
        register(areas, (10, 0, 10, 10), 100, 88)
        with self.assertRaises(ValueError):
            register(areas, (9, 0, 10, 10), 100, 83)
