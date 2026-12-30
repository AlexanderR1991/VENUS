"""Check the frozen direction trials and receipts without an FMAP cache."""
import runpy
import unittest

from tools import focus_overlap, survey_grid as g

check = runpy.run_path(str(g.SURVEY/'B233-136-check.py'))


class Forecast233Test(unittest.TestCase):
    def test_preselected_angles_and_distances(self):
        templates, _ = check['references']()
        expected = {f'99-{a}': dict(angles=[99, a], km=[4.35, 3.975]) for a in (135, 132, 138)}
        expected['117-72'] = dict(angles=[117, 72], km=[4.575, 5.625])
        self.assertEqual(templates, expected)

    def test_nine_crops_need_both_filters_and_both_looks_are_separate(self):
        def view(n, alternate=True):
            return {'x': dict(joint=n, full=True, alternate=alternate)}

        fields = [dict(views=dict(Left=view(9), Right=None)),
                  dict(views=dict(Left=view(9, False), Right=view(8))),
                  dict(views=dict(Left=view(9), Right=view(9)))]
        result = check['summarise'](fields, 'x')
        self.assertEqual((result['validViews'], result['missingViews']), (5, 1))
        self.assertEqual((result['full'], result['bothFilters'], result['strictViews']), (5, 4, 3))
        self.assertEqual((result['comparableFields'], result['strictBoth']), (2, 1))
        self.assertEqual(result['byLook']['Right']['joint0to9'], [0]*8+[1, 1])

    def test_all_standard_fields_and_detail_receipt(self):
        doc = g.read(check['OUTPUT'])
        templates, origins = check['references']()
        self.assertEqual((doc['templates'], doc['references']), (templates, origins))
        self.assertEqual((doc['primary'], doc['control']), ('99-135', '117-72'))
        self.assertEqual(doc['plan'], g.digest(check['PLAN'].read_bytes()))
        self.assertEqual(doc['payload_sha256'], g.identity(g.read(g.ROOT/doc['source'])['records']))
        self.assertEqual(doc['addedAreaKm2'], 0)
        expected = [(f'V233-{i}', f'{a}{b}') for i in range(136, 144) for a in 'AB' for b in range(1, 5)]
        self.assertEqual([(r['id'], r['field']) for r in doc['records']], expected)
        self.assertEqual(doc['summary'], {k: check['summarise'](doc['records'], k) for k in templates})
        self.assertEqual([(r['id'], r['field']) for r in doc['records'] if r['views']['Left'] is None],
                         [('V233-141', 'A2')])
        self.assertTrue(all(r['views']['Right'] is None for r in doc['records']))
        self.assertEqual(doc['summary']['99-135']['joint0to9'], [61, 2]+[0]*8)
        self.assertEqual(doc['summary']['99-132']['joint0to9'], [61, 1, 0, 1]+[0]*6)
        self.assertTrue(all(summary['strictViews'] == 0 for summary in doc['summary'].values()))
        focus_overlap.check('B233-136')
        self.assertEqual(doc['second'], g.read(g.SURVEY/'B233-136-focus.json')['digest'])

    def test_post_hoc_control_keeps_field_and_angles_fixed(self):
        doc = g.read(check['OUTPUT'])
        control = doc.pop('offsetControl')
        self.assertEqual(doc.pop('beforeOffsetControl'), g.identity(doc))
        self.assertTrue(control['exploratory'])
        self.assertEqual((control['window'], control['x'], control['y']), ('V233-137', 192, 0))
        trials = control['trials']
        self.assertEqual([t['km'] for t in trials], [[4.35, 3.975], [5.85, 3.975], [4.35, 5.85], [5.85, 5.85]])
        for i, t in enumerate(trials):
            self.assertEqual(t['angles'], [99, 138])
            self.assertIsNone(t['views']['Right'])
            self.assertEqual(t['views']['Left'], dict(full=i == 3, alternate=i == 3, joint=9 if i == 3 else 0))
