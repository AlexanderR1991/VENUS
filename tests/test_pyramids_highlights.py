"""Comparison pins are a separate selection, never promoted to detections."""
import unittest
from unittest.mock import patch

from tools import atlas_findings as atlas


SOURCE = "research/review/example.json"
CENTRE = dict(x=191.5, y=191.5)


def view(*, directions=(), sides=(), **contours):
    return dict(valid=384**2, shapes=dict(sidelook=dict(hits=sides)),
                directions=dict(hits=directions),
                contours={k: dict(best=contours.get(k)) for k in ("arc", "dark", "junction")})


def select(views):
    windows = {key: dict(id=key, counted=key != "excluded", shape=[768, 1536],
                         boundsDeg=dict(north=2, south=-2, west=359, east=363),
                         followUp=dict(result="unrelated")) for key in views}
    records = [dict(id=key, views=row) for key, row in views.items()]
    with patch.object(atlas, "read", return_value=dict(records=records)):
        return atlas.highlights(windows, [dict(source=SOURCE)])


class HighlightTests(unittest.TestCase):
    def test_reference_and_fixed_pair_selection(self):
        pair = dict(CENTRE, field="A1", joint=9, angles=[81, 168], km=[4.95, 4.8],
                    score=.0588, opposite=None)
        reference = dict(pair, field="A3", x=959.5)
        fixed = dict(full=True, alternate=True, joint=7)
        match = dict(pair, opposite=fixed)
        better = dict(match, field="A2", x=575.5, score=.09)
        rejected = [dict(match, score=.9, opposite=dict(fixed, **change))
                    for change in (dict(full=False, joint=9), dict(alternate=False, joint=9), dict(joint=5))]
        candidates = [*rejected, dict(match, joint=8, score=.8),
                      dict(match, score=.8, opposite=dict(fixed, joint=6)), match, better]
        ref, comparison = select(dict(PIA00149=dict(Left=view(directions=[reference]), Right=None),
                                      B=dict(Right=view(directions=candidates))))
        self.assertEqual((ref["status"], ref["opposite"], ref["lon"], ref["lat"]),
                         ("reference", None, 1.5, 1))
        self.assertEqual((comparison["field"], comparison["look"], comparison["primary"],
                          comparison["opposite"], comparison["strength"]), ("A2", "Right", 9, 7, .09))
        self.assertIsNone(comparison["followUp"])
        self.assertEqual(comparison["source"], SOURCE)

    def test_contour_controls_and_weakest_score(self):
        good = dict(CENTRE, radius_px=16, score=.3, opposite=.2, controls=4, control_max=.01)
        higher = dict(good, score=.5, opposite=.4)
        views = dict(A=dict(Left=view(arc=good, dark=higher, junction=good)),
                     B=dict(Left=view(arc=dict(good, score=.8, opposite=.1), dark=good)),
                     C=dict(Right=view(arc=dict(higher, controls=3), junction=dict(higher, control_max=.5))),
                     excluded=dict(Left=view(arc=higher)))
        points = select(views)
        self.assertEqual([(p["family"], p["strength"]) for p in points],
                         [("arc", .2), ("dark", .4), ("junction", .2)])
        self.assertTrue(all(p["status"] == "exploratory" and p["window"] == "A" for p in points))
        self.assertEqual(select(dict(A=dict(Left=view(arc=dict(good, opposite=None),
                                                     dark=dict(good, opposite=0))))), [])

    def test_only_strict_sidelook_hits_at_most_two_distinct_windows(self):
        side = dict(CENTRE, strict=True, score=.71, opposite=0, oppositeStrict=False,
                    side_px=20, side_seams=.83)
        views = dict(A=dict(Left=view(sides=[side, dict(side, strict=False, score=.99)]),
                            Right=view(sides=[dict(side, score=.72)])),
                     B=dict(Left=view(sides=[dict(side, score=.69)])),
                     C=dict(Left=view(sides=[dict(side, score=.7)])))
        a, c = select(views)
        self.assertEqual((a["window"], a["primary"], a["opposite"], a["status"]),
                         ("A", .72, 0, "opposite_failed"))
        self.assertEqual(c["window"], "C")
        self.assertEqual(select(views), select(dict(reversed(views.items()))))


if __name__ == "__main__":
    unittest.main()
