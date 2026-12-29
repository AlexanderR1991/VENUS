"""Planar, synthetic fixtures only. No picture of the pyramid is used."""
import unittest

from tools.giza_joint import example, measure


class JointTest(unittest.TestCase):
    def test_projective_minimal_and_redundant(self):
        for count in (4, 5):
            data = example()
            if count == 5:
                data["fit"].append(data["holdout"].pop())
            result = measure(data)
            self.assertEqual(result["origin"], "synthetic")
            self.assertEqual(len(result["fit_errors_mm"]), count)
            self.assertAlmostEqual(result["west_mm"], 1400)
            self.assertAlmostEqual(result["east_mm"], 1200)
            self.assertAlmostEqual(result["west_minus_east_mm"], 200)
            self.assertLess(max(result["holdout_errors_mm"]), 1e-8)

    def test_holdout_never_adjusts_the_model(self):
        data = example()
        data["holdout"][0][3] += .003
        result = measure(data)
        self.assertAlmostEqual(result["holdout_errors_mm"][0], 3)
        self.assertAlmostEqual(result["west_minus_east_mm"], 200)
        data["holdout"][0][3] += .01
        with self.assertRaisesRegex(ValueError, "holdout"):
            measure(data)

    def test_bad_controls(self):
        data = example()
        for change in (dict(fit=data["fit"][:3]), dict(holdout=[]),
                       dict(holdout=data["fit"][:1]),
                       dict(fit=[[i, 1, i, 0] for i in range(4)]),
                       dict(holdout=[[42, 42, .1, float("nan")]]),
                       dict(limit_mm=float("inf")), dict(limit_mm=0)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                measure({**data, **change})

    def test_bad_marks(self):
        data = example()
        for change in (dict(F20=data["F21"], F21=data["F20"]),
                       dict(F20={"W": data["F20"]["E"], "E": data["F20"]["W"]}),
                       dict(F20={**data["F20"], "W": data["fit"][0][:2]}),
                       dict(F20={**data["F20"], "W": [500, 300]}),
                       dict(F21={**data["F21"], "E": [2000, 1000]})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                measure({**data, **change})
