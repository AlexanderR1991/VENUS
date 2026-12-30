"""Preserve original choices and distinguish exact from display ties, B180-048."""
import runpy
import unittest

from tools import survey_grid as g


refine = runpy.run_path(str(g.SURVEY/'B180-048-refine.py'))
readings = runpy.run_path(str(g.SURVEY/'B180-048-readings.py'))


class Ties180Test(unittest.TestCase):
    def test_exact_peaks_keep_their_own_origins(self):
        poses = [(10, 4, 20, 0, .51), (45, 4, 20, 0, .5099999), (24, 4, 20, 0, .51)]
        origins = [[10, 5], [44, 4], [23, 5]]
        ties = refine['details'](poses, origins, None)
        self.assertEqual([x['seed'] for x in ties], [origins[0], origins[2]])
        self.assertEqual([x['index'] for x in ties], [0, 2])
        self.assertTrue(all(x['opposite'] is None for x in ties))
        with self.assertRaises(ValueError):
            refine['details'](poses, origins[:2], None)

    def test_selected_location_remains_separate_from_nearest(self):
        mark = dict(x=8, y=12, valid=True)
        poses = dict(selected=[28, 12], ties=[dict(pose=[28, 12]),dict(pose=[12, 12])])
        d = readings['distances'](mark, poses)
        self.assertEqual(d, dict(selectedKm=1.5, exactKm=[1.5, .3], within1km=[False, True]))
        self.assertIsNone(readings['distances'](mark, None))
        self.assertIsNone(readings['distances'](dict(mark, valid=False), poses))

    def test_unrounded_distance_sets_the_flag(self):
        mark = dict(x=0, y=0, valid=True)
        poses = dict(selected=[0, 0], ties=[dict(pose=[13.33333, 0]),dict(pose=[13.33334, 0])])
        d = readings['distances'](mark, poses)
        self.assertEqual(d['exactKm'], [1.0, 1.0])
        self.assertEqual(d['within1km'], [True, False])
