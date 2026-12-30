"""One-pixel transfer controls with synthetic outcomes and the frozen prior receipts."""
import runpy
import unittest
from unittest.mock import patch

from tools import survey_controls as sc, survey_grid as g


class FirstLagTransfer008(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = runpy.run_path(str(g.SURVEY/'B079-008-check.py'))

    def test_only_first_lag_changes(self):
        templates, ref = self.code['references']()
        self.assertEqual(ref['look'], 'Left')
        self.assertEqual(ref['digest'], g.identity(g.read(g.ROOT/ref['transfer'])))
        self.assertEqual(len(templates), 4)
        for key, angles, lags in [('V079-005-A2', [123, 171], [74, 75]), ('V079-007-A1', [75, 39], [75, 74])]:
            for name, lag in zip([key, key+'-swapped'], lags):
                self.assertEqual(templates[name], dict(angles=angles, km=[round(.075*lag, 3), 4.05]))

    def test_both_original_filters_required(self):
        path = self.code['TRANSFER']
        prior, read = g.read(path), g.read
        trial, = (t for t in prior['pairs'][1]['trials'] if t['delta'] == 0)
        with patch.object(g, 'read', side_effect=lambda p: prior if p == path else read(p)):
            trial['alternate'] = False
            with self.assertRaisesRegex(ValueError, 'left pair'):
                self.code['references']()
            prior['payload_sha256'] = '0'*64
            with self.assertRaisesRegex(ValueError, 'source measurements'):
                self.code['references']()

    def test_comparisons_stay_in_same_field_and_look(self):
        yes = dict(joint=9, full=True, alternate=True)
        no = dict(yes, joint=8)
        bad = dict(yes, full=False, alternate=False)

        def look(a, b):
            return {'key': a, 'key-swapped': b}

        fields = [
            dict(views=dict(Left=look(yes, no), Right=look(no, yes))),
            dict(views=dict(Left=None, Right=look(yes, yes))),
            dict(views=dict(Left=look(yes, bad), Right=look(no, dict(no, full=False)))),
            dict(views=dict(Left=None, Right=None)),
        ]
        self.assertEqual(self.code['contrast'](fields, 'key'),
                         dict(validViews=5, jointChanged=2, fullChanged=2, alternateChanged=1,
                              eitherFilterChanged=2, originalOnly=2, swappedOnly=1, both=1, neither=1))

    def test_different_validity_from_numeric_replay(self):
        tile = dict(id='test')
        record = dict(id='test', views=dict(Left=dict(directions=dict(valid=1, fields=8)), Right=None))
        blank = dict(views=dict(Left=None, Right=None))
        with patch.object(sc, 'field_width', return_value=1536), patch.object(sc, 'fields', return_value=[blank]*8):
            with self.assertRaisesRegex(ValueError, 'coverage'):
                self.code['fixed_transfer']([tile], [record])
