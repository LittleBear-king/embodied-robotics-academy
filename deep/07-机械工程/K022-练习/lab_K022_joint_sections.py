#!/usr/bin/env python3
"""Teaching-only direct-load checks, N and mm. No hardware, no files or network."""
from dataclasses import dataclass
from math import isfinite, pi
import unittest


def positive(value):
    if not isfinite(value) or value <= 0:
        raise ValueError("expected a finite positive input")
    return value


def circle(d):
    return pi * positive(d)**2 / 4


@dataclass(frozen=True)
class Mode:
    name: str
    load: float
    area: float
    limit: float

    def __post_init__(self):
        positive(self.area)
        positive(self.limit)
        if not isfinite(self.load) or self.load < 0:
            raise ValueError("mode needs a finite load magnitude")

    @property
    def stress(self):
        return self.load / self.area

    @property
    def utilization(self):
        return self.stress / self.limit


def lug(name, f, d, t, hole, width, edge):
    positive(d)
    positive(t)
    positive(hole)
    if hole < d:
        raise ValueError("drawing mismatch: hole smaller than pin")
    return [
        Mode(name + "/bearing", f, t*d, 80),
        Mode(name + "/net-tension", f, t*(width-hole), 100),
        Mode(name + "/edge-shear-model", f, 2*t*(edge-hole/2), 60),
    ]


def split(f, left_fraction):
    if not isfinite(f) or f < 0 or not 0 <= left_fraction <= 1:
        raise ValueError("invalid applied force or load fraction")
    left = f*left_fraction
    return left, f-left


def single():
    f, d = 300, 4
    return [Mode("pin/single", f, circle(d), 36)] + lug("single", f, d, 2, 4.2, 10, 5)


def double(left_fraction=0.5, left_core=4, right_core=4):
    f, d = 300, 4
    left, right = split(f, left_fraction)
    return (
        [Mode("pin/left", left, circle(left_core), 36),
         Mode("pin/right", right, circle(right_core), 36)] +
        lug("left", left, d, 2, 4.2, 10, 5) +
        lug("right", right, d, 2, 4.2, 10, 5) +
        lug("center", f, d, 2, 4.2, 10, 5)
    )


def governing(modes):
    highest = max(row.utilization for row in modes)
    return [row.name for row in modes if abs(row.utilization-highest) < 1e-12]


class SectionChecks(unittest.TestCase):
    def test_pin_plane_count_and_forces(self):
        self.assertAlmostEqual(single()[0].stress, 75/pi)
        self.assertAlmostEqual(double()[0].stress, 37.5/pi)
        self.assertEqual(sum(mode.load for mode in double()[:2]), 300)
        self.assertEqual(sum(mode.load for mode in double(.8)[:2]), 300)

    def test_plate_sections_use_different_widths(self):
        _, bearing, net, edge = single()
        self.assertEqual(bearing.area, 8)
        self.assertAlmostEqual(net.area, 11.6)
        self.assertAlmostEqual(edge.area, 11.6)
        self.assertEqual(bearing.stress, 37.5)
        self.assertNotEqual(net.utilization, edge.utilization)

    def test_double_nominal_shifts_the_governing_mode(self):
        self.assertEqual(governing(single()), ["pin/single"])
        self.assertEqual(governing(double()), ["center/bearing"])
        self.assertEqual(governing(double(.8)), ["pin/left"])
        self.assertAlmostEqual([x.stress for x in double() if x.name == "center/bearing"][0], 37.5)

    def test_handoff_between_center_and_pin(self):
        switch = .225*pi
        self.assertEqual(governing(double(switch-.001)), ["center/bearing"])
        self.assertEqual(governing(double(switch)), ["pin/left", "center/bearing"])
        self.assertEqual(governing(double(switch+.001)), ["pin/left"])

    def test_reduced_shank_section_on_one_actual_plane(self):
        modes = double(.8, 3, 4)
        self.assertAlmostEqual(modes[0].stress, 320/(3*pi))
        self.assertGreater(modes[0].utilization, .94)
        self.assertLess(modes[0].utilization, .95)
        self.assertEqual(governing(modes), ["pin/left"])

    def test_edge_and_tensile_areas_can_change_separately(self):
        _, net1, edge1 = lug("near", 300, 4, 2, 4.2, 10, 3)
        _, net2, edge2 = lug("far", 300, 4, 2, 4.2, 10, 5)
        self.assertEqual(net1.area, net2.area)
        self.assertGreater(edge1.utilization, 1)
        self.assertLess(edge2.utilization, 1)

    def test_incomplete_geometry_and_single_side_contact(self):
        with self.assertRaises(ValueError):
            double(1.01)
        with self.assertRaises(ValueError):
            lug("invalid", 300, 4, 2, 4.2, 10, 2.1)
        with self.assertRaises(ValueError):
            lug("invalid", 300, 4, 2, 3.9, 10, 5)
        self.assertEqual(double(1)[1].load, 0)
        self.assertEqual(double(1)[0].stress, single()[0].stress)


if __name__ == "__main__":
    unittest.main(verbosity=2)
