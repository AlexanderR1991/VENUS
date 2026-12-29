"""Read-only checks for the interpretation of existing visual alerts."""
import unittest

from tools import visual_context as context


class VisualContextTest(unittest.TestCase):
    def test_window_weighting_and_unknown_heights(self):
        def mark(i, window, height):
            return dict(id=str(i), window=window, heightM=height, lat=41.1, lon=67.)
        data = dict(alerts=[mark(1, 'a', 100), mark(2, 'a', 99), mark(3, 'b', 110),
                            mark(4, 'b', None)],
                    masks={'a': dict(valid=6, unknown=2, land={'310': 1}),
                           'b': dict(valid=100, unknown=0, land={'310': 80})})
        result = context.compare(data, {'310': 100})
        self.assertEqual((result['knownHeights'], result['alertWindows']), (3, 2))
        self.assertEqual(result['water']['310'], dict(levelM=100, observedLand=2, expectedLand=1.3))
        self.assertEqual(len(result['matches']), 4)
        data['masks']['a']['unknown'] = 6
        with self.assertRaises(ValueError):
            context.compare(data, {'310': 100})

    def test_reference_examples_allow_later_alerts(self):
        result = context.report()
        examples = {item['id']: item['name'] for item in result['matches']}
        for name, ids in {'Khatun': ['9c7097c5'], 'Mu Guiying': ['579384f1'],
                          'Jeanne': ['81cf806c'], 'Kylli': ['e201b666'],
                          'Adivar': ['49289dc6', 'b5c6f03f']}.items():
            for code in ids:
                self.assertEqual(examples[code], name)

    def test_uncounted_overlap_keeps_crater_match_without_water_comparison(self):
        data = dict(alerts=[dict(id='mark', window='overlap', heightM=100, lat=41.1, lon=67.)],
                    masks={})
        for key in (None, 'overlap'):
            r = context.compare(data, {'310': 100}, key)
            self.assertEqual(r['matches'][0]['name'], 'Kylli')
            self.assertEqual((r['knownHeights'], r['waterEligible'], r['missingMasks']),
                             (1, 0, ['mark']))
            self.assertEqual(r['water']['310']['observedLand'], 0)

    def test_window_and_missing_match(self):
        result = context.report('V078-171')
        self.assertEqual(result['matches'], [])
        near = {item['id']: item for item in result['nearestOfFive']}
        self.assertEqual(near['c87d2061']['name'], 'Kylli')
        self.assertAlmostEqual(near['c87d2061']['distanceKm'], 122.225, places=3)
        self.assertEqual(result['water']['310']['expectedLand'], .330)
        self.assertEqual(context.report('A19')['alerts'], 0)
        with self.assertRaises(ValueError):
            context.report('unknown-window')


if __name__ == '__main__':
    unittest.main()
