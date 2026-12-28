"""Known positions for the planetary sweep, including all sector edges."""
import math
import unittest

import numpy as np

from tools.pyramid_global import HALF, STEP, inverse


class TestPlanet(unittest.TestCase):
    def test_angular_coordinates(self):
        for phi in range(-75,76,30):
            lat0 = math.radians(phi)
            for lat in (phi-14.99,phi,phi+14.99):
                for longitude in (-15, 0, 15):
                    # Independent forward check on the unit sphere.
                    a, b = math.radians(lat), math.radians(longitude)
                    east = math.cos(a)*math.sin(b)
                    north = math.cos(lat0)*math.sin(a)-math.sin(lat0)*math.cos(a)*math.cos(b)
                    d = math.asin(math.hypot(east,north))
                    self.assertLess(d/STEP+128,HALF)
                    got = inverse(east/np.sinc(d/np.pi), north/np.sinc(d/np.pi),phi)
                    np.testing.assert_allclose(got,[lat,longitude],atol=1e-8)
