"""Synthetic controls for starting a new FMAP band at the western map edge."""
import unittest
from unittest.mock import patch

import numpy as np

from tools import pyramid_strip, survey_controls as sc, survey_grid as grid
from tools.edge_trial import bounds
from tools.pyramid_atlas import point
from tools.scan_footprints import extent


def tiles(job):
    return [dict(tile, Left='L', Right='R') for tile in grid.windows(job)]


class RowStart(unittest.TestCase):
    def test_internal_seams_only(self):
        target = tiles('B079-000')
        raw = np.full((768, 2024), 42, dtype='u1')
        with patch.object(sc, 'tiles', side_effect=tiles) as batches, \
                patch.object(sc, 'fields', return_value=[]) as fields, \
                patch.object(pyramid_strip, 'load_strip', return_value=raw), \
                patch.object(pyramid_strip, 'seam', return_value=dict(hits=[], best=None)) as seam:
            data = sc.run('B079-000')
        batches.assert_called_once_with('B079-000')
        self.assertIsNone(data['previous'])
        self.assertEqual([c.args[0] for c in fields.call_args_list], target)
        self.assertEqual(seam.call_count, 7)
        self.assertEqual(data['seams']['sourceWindows'], target)
        self.assertEqual([r['windows'] for r in data['seams']['records']],
                         [[a['id'], b['id']] for a, b in zip(target, target[1:])])

    def test_predecessor_required_inside_row(self):
        with patch.object(sc, 'tiles', side_effect=tiles), \
                patch.object(sc, 'fields', return_value=[]) as fields, \
                patch.object(pyramid_strip, 'run') as check:
            with self.assertRaisesRegex(ValueError, 'Omit --previous'):
                sc.run('B079-000', 'B078-240')
            with self.assertRaisesRegex(ValueError, 'Provide --previous'):
                sc.run('B079-008')
            with self.assertRaises(ValueError):
                sc.run('B079-016', 'B079-000')
            with self.assertRaises(ValueError):
                sc.run('B079-008', 'B078-240')
            check.assert_not_called()
            result = sc.run('B079-008', 'B079-000')
            self.assertEqual(result['previous'], 'B079-000')
            self.assertEqual([c.args[0] for c in fields.call_args_list], tiles('B079-008'))
            check.assert_called_once_with([tiles('B079-000')[-1], *tiles('B079-008')],
                                          sc.CACHE, variable_width=True)

    def test_western_edge_uses_continuous_east_longitudes(self):
        source = grid.read(grid.ROOT/'atlas/sources.json')['Left']['transform']
        target = tiles('B079-000')
        boxes = [extent(tile['window'], source) for tile in target]
        self.assertEqual(boxes[0]['north'], extent(tiles('B078-240')[-1]['window'], source)['south'])
        self.assertGreaterEqual(boxes[0]['west'], 180)
        self.assertAlmostEqual(boxes[0]['west'], 180, places=4)
        for a, b in zip(boxes, boxes[1:]):
            self.assertEqual(a['east'], b['west'])
        for tile, box in zip(target, boxes, strict=True):
            self.assertEqual(sc.field_width(tile), 1536)
            for x in (0, 1535):
                pos = point(dict(x=x, y=384, side_px=20), bounds(tile['window']), (768, 1536))
                self.assertLess(box['west'], pos['lon_e'])
                self.assertLess(pos['lon_e'], box['east'])
