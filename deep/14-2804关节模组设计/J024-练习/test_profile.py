import math
import unittest

from profile_model import Gear, rack_margin, involute, operating_angle


class Tests(unittest.TestCase):
    def test_geometry_scales_with_module(self):
        a, b = Gear(20, 1, 20), Gear(20, .5, 20)
        self.assertAlmostEqual(a.pitch, 10)
        for k in ("pitch", "base", "outside"):
            self.assertAlmostEqual(getattr(a, k), 2 * getattr(b, k))

    def test_twenty_degrees_boundary_is_above_seventeen(self):
        self.assertGreater(rack_margin(Gear(18, 1, 20)), 0)
        self.assertLess(rack_margin(Gear(17, 1, 20)), 0)
        self.assertLess(rack_margin(Gear(16, 1, 20)), 0)

    def test_other_pressure_angle_or_rack_height_changes_screen(self):
        self.assertGreater(rack_margin(Gear(16, 1, 25)), 0)
        self.assertGreater(rack_margin(Gear(16, 1, 20), height=.90), 0)

    def test_internal_or_shifted_refused(self):
        for kind, shift in (("internal", 0), ("external", .2)):
            with self.assertRaises(ValueError):
                rack_margin(Gear(20, 1, 20), kind=kind, shift=shift)

    def test_taut_string_involute_radial_and_angular(self):
        gear = Gear(20, 1, 20)
        phi = gear.angle
        p = involute(gear.base, math.tan(phi))
        self.assertAlmostEqual(math.hypot(*p), gear.pitch)
        self.assertAlmostEqual(math.atan2(p[1], p[0]), math.tan(phi)-phi)
        with self.assertRaises(ValueError):
            involute(gear.base, -1)

    def test_external_operating_center_and_scope(self):
        a, b = Gear(20, 1, 20), Gear(40, 1, 20)
        self.assertAlmostEqual(operating_angle(a, b, 30), math.radians(20))
        self.assertGreater(operating_angle(a, b, 31), a.angle)
        with self.assertRaises(ValueError):
            operating_angle(a, b, 20)
        with self.assertRaises(ValueError):
            operating_angle(a, Gear(40, .5, 20), 30)
