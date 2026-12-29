"""Fixed V078-240 A2 predictions, controls and co-occurrence without new FMAP data."""
import runpy
import unittest
from unittest.mock import patch

from tools import survey_controls as sc, survey_grid as g


class FixedTransfer079(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code = runpy.run_path(str(g.SURVEY/'B079-000-check.py'))

    def test_reference_angles_and_swapped_distances(self):
        templates, ref = self.code['references']()
        self.assertEqual(ref['payload_sha256'], g.identity(g.read(g.ROOT/ref['source'])['records']))
        self.assertEqual(len(templates), 5)
        for angle in (114, 117, 120):
            key = f'A2-{angle}'
            self.assertEqual(templates[key], dict(angles=[45, angle], km=[5.25, 4.125]))
            if angle != 114:
                self.assertEqual(templates[key+'-swapped'], dict(angles=[45, angle], km=[4.125, 5.25]))
        self.assertEqual(self.code['PREDICTIONS'], ('A2-117', 'A2-120'))

    def test_reject_modified_reference(self):
        receipt = g.read(self.code['TRANSFER'])
        read = g.read
        with patch.object(g, 'read', side_effect=lambda p: receipt if p == self.code['TRANSFER'] else read(p)):
            receipt['pairs'][0]['trials'][2]['angles'][1] = 123
            with self.assertRaisesRegex(ValueError, 'rotation'):
                self.code['references']()
            receipt['payload_sha256'] = '0'*64
            with self.assertRaisesRegex(ValueError, 'source measurements'):
                self.code['references']()

    def test_two_angles_must_pass_in_same_field_and_look(self):
        yes = dict(joint=9, full=True, alternate=True)
        no = dict(yes, joint=8)

        def look(first, second):
            return {'A2-117': first, 'A2-120': second}

        def field(left, right=None):
            return dict(views=dict(Left=left, Right=right))

        rows = [field(look(yes, no), look(no, yes)), field(None, look(yes, yes)),
                field(look(yes, dict(yes, full=False)), look(dict(yes, alternate=False), yes)),
                field(look(yes, yes), look(yes, yes))]
        summary = self.code['joint_summary'](rows)
        self.assertEqual(summary['validViews'], 7)
        self.assertEqual(summary['missingViews'], 1)
        self.assertEqual(summary['strictViews'], 3)
        self.assertEqual(summary['comparableFields'], 3)
        self.assertEqual(summary['strictBoth'], 1)
        self.assertEqual(summary['minimumJoint0to9'][-2:], [2, 5])

    def test_field_mask_must_match_review(self):
        batch = dict(records=[dict(tile=dict(id='synthetic'))])
        view = dict(directions=dict(fields=8, valid=1))
        record = dict(id='synthetic', views=dict(Left=view, Right=None))
        missing = dict(views=dict(Left=None, Right=None))
        with patch.object(sc, 'field_width', return_value=1536), \
                patch.object(sc, 'fields', return_value=[missing]*8):
            with self.assertRaisesRegex(ValueError, 'coverage'):
                self.code['fixed_transfer'](batch, [record])
