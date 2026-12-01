from dataclasses import replace
from math import cos, sin, pi, hypot, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET
from geometry import Geometry,BASE,bounds,route,STRAIGHT,PAPER_DETOUR,nearest,svg


class GeometryTest(unittest.TestCase):
    def test_plane_disk_extreme_by_independent_angle_scan(self):
        lo,hi=bounds(BASE)["axial_interval_mm"]
        r=BASE.face_radius_mm
        z=[BASE.center_gap_mm+r*(BASE.tilt_x*cos(i*pi/2000)+BASE.tilt_y*sin(i*pi/2000))
           for i in range(4000)]
        self.assertAlmostEqual(lo,min(z)-.08,places=6)
        self.assertAlmostEqual(hi,max(z)+.08,places=6)

    def test_radial_interval_uses_hypotenuse_not_one_axis(self):
        r=bounds(BASE)
        self.assertAlmostEqual(r["radial_upper_mm"],hypot(.14,.10))
        self.assertEqual(r["radial_demo_only"],"within_fixture_window")
        shifted=bounds(replace(BASE,center_gap_mm=1.37,x_offset_mm=.25))
        self.assertGreater(shifted["axial_interval_mm"][1],1.4)
        self.assertGreater(shifted["radial_upper_mm"],.25)

    def test_polyline_evidence_separate_from_sensor_gap(self):
        self.assertEqual(route(STRAIGHT),(-1.2,8,False))
        c,length,ok=route(PAPER_DETOUR)
        self.assertAlmostEqual(c,1.8)
        self.assertAlmostEqual(length,4+2*sqrt(13))
        self.assertTrue(ok)
        self.assertFalse(route(PAPER_DETOUR,max_length=11)[2])

    def test_segment_projection_endpoint_and_closed_contact(self):
        self.assertAlmostEqual(nearest((0,0),(2,0),(-4,3)),5)
        self.assertAlmostEqual(route(STRAIGHT,keep_out_center=(6,1.2))[0],0)
        self.assertFalse(route(STRAIGHT,keep_out_center=(6,1.2))[2])
        with self.assertRaises(ValueError):
            route(((2,0),(1,0)))

    def test_bad_inputs_and_svg(self):
        with self.assertRaises(ValueError):
            bounds(Geometry(face_radius_mm=0))
        with TemporaryDirectory() as d:
            dst=Path(d)/"recheck.svg"
            svg(dst)
            ET.parse(dst)
            frozen=Path(__file__).parent/"对中与线缆.svg"
            self.assertEqual(dst.read_bytes(),frozen.read_bytes())
