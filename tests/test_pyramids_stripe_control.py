"""The fixed-shift stripe control uses reviewed parameters, never cached images."""
import json
import unittest

from tools import stripe_control as control


class StripeControlTests(unittest.TestCase):
    def test_six_historical_pairs_at_five_locations(self):
        result = control.report()
        json.dumps(result, allow_nan=False)
        s = result['summary']
        self.assertEqual(s['preselected'], s['oppositeAvailable'] + s['oppositeMissing'])
        self.assertEqual(s['oppositeAvailable'], s['selected'] + s['notSelected'])
        self.assertEqual(s['selected'], s['tested'] + s['untestable'])
        # New windows may contribute more pairs. Keep the historical sample fixed.
        rows = [p for p in result['pairs'] if p['id'] in ('A25','A26','A27') and p['status'] == 'tested']
        self.assertEqual(len(rows), 6)
        self.assertEqual(len({(p['id'], p['field']) for p in rows}), 5)
        for row in rows:
            self.assertTrue(row['passed'])
            self.assertEqual(row['synthetic'], dict(joint=9, full=True, alternate=True))

    def test_single_window_and_projection(self):
        record = control.report('A27')
        self.assertEqual(record['summary']['passed'], 3)
        self.assertEqual({p['id'] for p in record['pairs']}, {'A27'})
        a2 = next(p for p in record['pairs'] if p['field'] == 'A2')
        self.assertAlmostEqual(a2['spacingKm'], 4.656, places=3)

    def test_missing_measured_zero_and_empty_window(self):
        missing, = control.report('PIA00149')['pairs']
        zero, = control.report('A01')['pairs']
        self.assertEqual(missing['status'], 'missing_opposite')
        self.assertIsNone(missing['opposite'])
        self.assertEqual(zero['status'], 'opposite_failed')
        self.assertEqual(zero['opposite']['joint'], 0)
        self.assertIsNone(zero['synthetic'])
        self.assertEqual(control.report('V078-216')['pairs'], [])
        with self.assertRaises(ValueError):
            control.report('unknown')

    def test_unusable_parameters_and_failed_filter(self):
        hit = dict(angles=[36, 36], km=[4.725, 5.925], opposite=dict(joint=9, full=True, alternate=True))
        self.assertEqual(control.diagnose(hit)['status'], 'not_evaluable')
        hit.update(angles=[36, 168], km=[4.725, 5.92])
        self.assertEqual(control.diagnose(hit)['status'], 'not_evaluable')
        hit['opposite']['alternate'] = False
        self.assertEqual(control.diagnose(hit)['status'], 'opposite_failed')


if __name__ == '__main__':
    unittest.main()
