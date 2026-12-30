"""Evidence gates, spatial controls and provenance for the Venus review colours."""
import json
import math
import unittest
from unittest.mock import patch

from tools import atlas_priority as priority, crater_context as craters, planet_context
from tools.atlas_priority import YES, MIX, NO, NA, evidence, grade


class PriorityRules(unittest.TestCase):
    def test_strongest_grades_require_full_support_and_independence(self):
        support = evidence(YES, YES, YES, YES, YES)
        self.assertEqual(grade(support), 'violet')
        self.assertEqual(grade(support, independent=True), 'orange')
        for dimension in priority.DIMS:
            with self.subTest(dimension=dimension):
                partial = dict(support, **{dimension: MIX})
                self.assertNotIn(grade(partial, independent=True), ('violet', 'orange'))
        self.assertEqual(grade(support, independent=True, blocked=True), 'green')
        self.assertEqual(grade(support, training=True), 'green')
        self.assertEqual(grade(support, trigger=False), 'gray')
        for invalid in ({'vision': YES}, dict(support, math='unknown')):
            with self.assertRaises(ValueError):
                grade(invalid)

    def test_reference_exception_does_not_override_a_failed_reverse(self):
        scene = evidence(YES, YES, MIX, MIX, NA)
        self.assertEqual(grade(scene, reference=True), 'violet')
        self.assertEqual(grade(scene, control=True), 'white')
        self.assertEqual(grade(dict(scene, reverse=NO), reference=True), 'green')
        for key in ('vision', 'math', 'place', 'geology'):
            self.assertNotEqual(grade(dict(scene, **{key: NA}), reference=True), 'violet')

    def test_blue_needs_control_math_place_and_either_image_or_reverse(self):
        candidate = evidence(YES, YES, YES, MIX, YES)
        for vision, reverse in [(YES, NA), (NA, YES), (YES, YES)]:
            e = dict(candidate, vision=vision, reverse=reverse)
            self.assertEqual(grade(e, control=True), 'blue')
            self.assertEqual(grade(e, control=False), 'white')
        for changes in [dict(math=MIX), dict(place=MIX), dict(geology=NA),
                        dict(vision=MIX, reverse=MIX)]:
            self.assertEqual(grade(dict(candidate, **changes), control=True), 'white')
        for dimension in priority.DIMS:
            with self.subTest(dimension=dimension):
                self.assertEqual(grade(dict(candidate, **{dimension: NO}), control=True), 'green')

    def test_positive_correlation_must_strictly_beat_all_eight_magnitudes(self):
        def fixed(r, last=-.2):
            return priority.fixed_controls(dict(opposite=r, offsetOpposite=[.1]*7 + [last]))

        self.assertEqual(fixed(.3), (YES, 8, 8))
        self.assertEqual(fixed(.3, -.3), (MIX, 8, 7))
        self.assertEqual(fixed(.3, -.4), (MIX, 8, 7))
        self.assertEqual(fixed(.3, None), (MIX, 7, 7))
        self.assertEqual(fixed(-.3), (MIX, 8, 8))
        self.assertEqual(fixed(0), (MIX, 8, 0))
        self.assertEqual(fixed(None), (NA, 0, None))


class SpatialTests(unittest.TestCase):
    def test_no_assessment_transfer_between_pyramid_poses(self):
        pose = dict(lat=20, lon=41, look='Right', score=.8, side=1.5, deg=80.898, opposite=.1)
        hit = dict(window='T', family='pyramid', lat=20, lon=41, look='Right',
                   primary=.8, side=1.5, deg=80.898, opposite=.1)
        self.assertTrue(priority.same_test(pose, hit, 'pyramid', 'T'))
        for changes in [dict(window='T2'), dict(family='grid'), dict(look='Left'),
                        dict(lat=20.000001), dict(lon=41.000001), dict(side=3),
                        dict(deg=81.898), dict(deg=None), dict(primary=.7), dict(opposite=None)]:
            with self.subTest(changes=changes):
                self.assertFalse(priority.same_test(pose, dict(hit, **changes), 'pyramid', 'T'))

    def test_direction_rounding_across_zero_preserves_field_and_shifts(self):
        pose = dict(id='T-A2', lat=-1.12345, lon=0, primary=[12, 3], secondary=[99, 4])
        hit = dict(window='T', family='direction', lat=-1.123454, lon=359.999996,
                   look='Left', field='A2', angles=[12, 99], km=[3, 4])
        self.assertTrue(priority.same_test(pose, hit, 'direction', 'T'))
        for changes in [dict(field='A1'), dict(look='Right'), dict(lon=.00001),
                        dict(angles=[12, 98]), dict(km=[3, 5])]:
            self.assertFalse(priority.same_test(pose, dict(hit, **changes), 'direction', 'T'))

    def test_nearby_note_is_context_even_at_the_same_pixel(self):
        window = dict(shape=[3, 5], boundsDeg=dict(north=1, south=-1, west=359, east=361))
        note = dict(x=500, y=500)
        visual = dict(views={'Left': dict(observation=note)})
        self.assertEqual(priority.point(window, note), (0, 0))
        pin = dict(lat=0, lon=0)
        self.assertEqual(priority.location(pin, window, visual, 'Left', 1), (MIX, 0))
        self.assertEqual(priority.location(pin, window, visual, 'Right', 1), (NA, None))
        self.assertEqual(priority.location(dict(pin, lon=1), window, visual, 'Left', 1)[0], NA)

    def test_crater_disc_uncertainty_and_field_are_distinct(self):
        margin = craters.MARGIN
        # A marker can be inside or outside the nominal disc and still be on its uncertain edge.
        distances = [0, 20-margin/2, 20+margin/2, 20+margin+2, 20+margin+5]
        rows = [[i, 0, math.degrees(d/craters.RADIUS), 20, 1] for i, d in enumerate(distances)]
        hits = craters.nearby(0, 0, rows, extent=3)
        self.assertEqual([(h['lpi'], h['zone'], h['nominal']) for h in hits],
                         [(0, 'inside', True), (1, 'edge', True), (2, 'edge', False), (3, 'field', False)])
        self.assertNotIn(3, [h['lpi'] for h in craters.nearby(0, 0, rows)])

    def test_longitude_seam_uses_the_short_arc(self):
        self.assertAlmostEqual(craters.km(0, 359.95, 0, .05), craters.RADIUS*math.radians(.1))
        hit, = craters.nearby(0, 359.95, [[1, 0, .05, 20, 1]])
        self.assertTrue(hit['nominal'])

    def test_registered_catalogue_and_changed_import(self):
        rows = craters.catalogue()
        khatun = next(h for h in craters.nearby(40.3, 87.2, rows) if h['lpi'] == 92)
        self.assertEqual((khatun['km'], khatun['radiusKm'], khatun['zone']), (0, 21.2, 'inside'))
        with self.assertRaises(ValueError):
            craters.compile_table(b'unknown release')
        with patch.object(craters, 'TABLE') as table:
            table.read_bytes.return_value = json.dumps(dict(rows=rows, source=craters.SOURCE, sha256='old'))
            with self.assertRaises(ValueError):
                craters.catalogue()


class RegisteredPriorities(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context = json.loads(planet_context.build())
        files = priority.files(cls.context)
        cls.doc = json.loads(files.pop(priority.OUTPUT))
        cls.records = cls.doc['records']
        cls.receipt, = map(json.loads, files.values())

    def test_all_measured_layers_and_no_simulated_points(self):
        crosses = priority.read(priority.ATLAS/'crossings.json')
        layers = {k: self.context[k] for k in ('finding', 'visual', 'pyramid', 'direction')}
        layers.update(radar=priority.read(priority.ATLAS/'ratings.json')['sites'], cross=crosses['sites'],
                      pair=priority.read(priority.ATLAS/'atla-pairs.json')['sites']+[crosses['example']])
        expected = {kind+':'+p['id']: priority.fingerprint(p) for kind, rows in layers.items() for p in rows}
        self.assertEqual({k: r['input'] for k, r in self.records.items()}, expected)
        self.assertEqual(self.receipt['atlas'], priority.fingerprint(self.doc))
        self.assertEqual(self.receipt['addedAreaKm2'], 0)
        self.assertEqual(self.receipt['grades'], {k: r['grade'] for k, r in self.records.items()})

    def test_lada_comparison_preserves_measurements_and_opposite_look(self):
        visual, patch = 'visual:ac59102a', 'finding:LADA-7-dark'
        for key in (visual, patch):
            if key == patch and key not in self.records:  # shortlist can change
                continue
            row = self.records[key]
            self.assertEqual((row['grade'], row['automaticGrade']), ('green', 'blue'))
            self.assertEqual(grade(row['evidence'], **row['rules']), 'blue')
            self.assertEqual(row['targeted']['type'], 'manual-comparison')
            self.assertNotEqual(row['automaticReason'], row['reason'])
        gallery = priority.read(priority.ATLAS/'gallery.json')
        views = {v['side']: v for v in gallery['rows'] if v['window'] == 'LADA-7'}
        self.assertEqual((views['Left']['grade'], views['Left']['atlas']), ('green', visual))
        self.assertIsNone(views['Right']['grade'])

    def test_manual_comparison_stays_with_its_source(self):
        key = 'finding:LADA-7-dark'
        case = priority.read(priority.REVIEW/'targeted.json')[key]
        views = {'LADA-7': {'views': {'Left': {'sha256': case['sha256']}}}}
        finding = {'id': 'LADA-7-dark', 'look': 'Left'}
        row = dict(window='LADA-7', grade='blue', input=case['input'],
                   reason=priority.both('Messung', 'Measurement'),
                   geo=priority.both('Ort', 'Place'), test=priority.both('Test', 'Test'))
        for change in (dict(input='0'*64), dict(sha256='0'*64), dict(look='Right'),
                       dict(grade='violet'), dict(automaticGrade='white'), dict(type='manual-review')):
            with self.assertRaises(ValueError):
                priority.targeted_review({key:row}, {key:dict(case, **change)}, views, [finding])
        with self.assertRaises(ValueError):
            priority.targeted_review({key:row}, {key:case}, views, [dict(finding, look='Right')])
        # A new strongest contrast must never inherit the old marker's grade.
        other = {'finding:other-dark':row}
        priority.targeted_review(other, {key:case}, views, [dict(finding, id='other-dark')])
        self.assertEqual(row['grade'], 'blue')

    def test_only_whole_maxwell_scene_qualifies_for_reference_exception(self):
        eligible = {k for k, r in self.records.items() if r['rules'].get('reference')}
        self.assertEqual(eligible, {'radar:PIA00149'})
        self.assertEqual(self.records['radar:PIA00149']['grade'], 'violet')
        self.assertNotEqual(self.records['direction:PIA00149-A3']['grade'], 'violet')
        # A matching identifier alone is insufficient if a neighbour also repeats.
        read = priority.read
        run = next(r for r in read(priority.REVIEW/'status.json')['runs'] if r['job'] == 'legacy')
        path = priority.ROOT/run['source']
        data = read(path)
        scene = next(r for r in data['records'] if r['id'] == 'PIA00149')
        a3 = next(h for h in scene['views']['Left']['directions']['hits'] if h['field'] == 'A3')
        a3['neighbours']['A1']['joint'] = 1
        with patch.object(priority, 'read', side_effect=lambda p: data if p == path else read(p)):
            changed = priority.evaluate(self.context)['records']['radar:PIA00149']
        self.assertFalse(changed['rules']['reference'])
        self.assertNotEqual(changed['grade'], 'violet')

    def test_failed_reverse_and_missing_reverse_remain_distinct(self):
        self.assertEqual(self.records['pyramid:T13']['evidence']['reverse'], NO)
        self.assertEqual(self.records['pyramid:TN02']['evidence']['reverse'], NA)
        self.assertTrue(self.records['pair:ATLA-2']['rules']['training'])

    def test_only_high_confidence_marker_contact_blocks_a_direction_field(self):
        field = next(p for p in self.context['direction'] if p['id'] == 'PIA00149-A3')
        # Move a synthetic catalogue centre due north of the actual A3 marker.
        for distance, confidence, zone, blocked in [
                (0, 1, 'inside', True), (21, 1, 'edge', True),
                (20+craters.MARGIN+1, 1, 'field', False), (0, 2, 'inside', False)]:
            with self.subTest(zone=zone, confidence=confidence):
                lat = field['lat'] + math.degrees(distance/craters.RADIUS)
                rows = [[1001, lat, field['lon'], 20, confidence]]
                with patch.object(craters, 'catalogue', return_value=rows):
                    result = priority.evaluate(self.context)['records']['direction:PIA00149-A3']
                self.assertEqual(result['craters'][0]['zone'], zone)
                self.assertEqual(result['rules'].get('blocked', False), blocked)

    def test_jeanne_rim_angles_and_old_fixed_directions(self):
        jeanne = self.records['radar:PIA00472']
        self.assertEqual(jeanne['grade'], 'green')
        self.assertEqual([(h['lpi'], round(h['delta'])) for h in jeanne['rimAngles']],
                         [(340, 6), (340, 7), (340, 12)])
        self.assertEqual([round(h['delta']) for h in jeanne['usgsAngles']], [3, 2, 5])
        self.assertEqual(self.records['direction:PIA00106-A1']['evidence']['reverse'], NO)
        self.assertEqual(self.records['direction:PIA00149-A3']['evidence']['reverse'], NA)
        self.assertEqual(self.records['direction:PIA00472-A4']['craters'], [])
        self.assertEqual(self.records['direction:PIA00147-B3']['evidence']['vision'], NA)

    def test_changed_observation_invalidates_only_its_review(self):
        reviews = priority.read(priority.REVIEW/'geology.json')
        self.assertEqual(priority.pending(self.context, reviews), {})
        first, *rest = self.context['visual']
        changed = dict(first, note=first['note']+' Ergänzung.')
        context = dict(self.context, visual=[changed, *rest])
        self.assertEqual(priority.pending(context, reviews),
                         {'visual:'+first['id']: priority.fingerprint(changed)})
        with self.assertRaisesRegex(ValueError, 'stale'):
            priority.evaluate(context)

    def test_stripes_can_pass_both_shifts_without_crossing(self):
        import numpy as np
        from tools.ridge_bearing import bearing, stripe
        reference = priority.read(priority.REVIEW/'ridge-bearing.json')
        for field in reference.values():
            self.assertEqual([stripe(field, s) for s in (-1, 1)], field['synthetic'])
            for item in field['synthetic']:
                self.assertEqual(item['fixed'], dict(joint=9, full=True, alternate=True))
        y, x = np.indices((384, 384))
        self.assertEqual(bearing(x, 2), (0., 1.))
        self.assertEqual(bearing(y, 2), (90., 1.))
        self.assertEqual(bearing(y*0, 2), (None, 0))
        self.assertEqual(self.records['finding:A27-direction-B3']['grade'], 'green')
