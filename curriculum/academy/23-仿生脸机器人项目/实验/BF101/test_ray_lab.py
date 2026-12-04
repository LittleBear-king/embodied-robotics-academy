import unittest
from math import isclose, nan, hypot
from dataclasses import replace
from ray_lab import *

class Cases(unittest.TestCase):
    def setUp(self):
        self.c=Camera()
        self.p=Packet((420,240))

    def test_same_pixel_does_not_imply_same_pose(self):
        a,b=demo()["same_nose"]
        self.assertEqual(a["nose_px"],b["nose_px"])
        self.assertNotEqual(a["template_yaw_deg"],b["template_yaw_deg"])
        self.assertNotEqual(a["neighbor_px"],b["neighbor_px"])

    def test_scale_unobservable(self):
        self.assertEqual(project((.2,.1,1),self.c),project((.6,.3,3),self.c))

    def test_behind_camera(self):
        with self.assertRaises(ValueError): project((2,1,-1),self.c)

    def test_center_is_known(self):
        self.assertEqual(observe(replace(self.p,uv=(320,240)),self.c,1010)["ray"],(0.,0.,1.))

    def test_missing_is_not_center(self):
        no=observe(replace(self.p,uv=None),self.c,1010)
        self.assertIsNone(no["ray"]); self.assertEqual(no["status"],"no_detection")

    def test_ray_has_unit_length(self):
        self.assertAlmostEqual(hypot(*observe(self.p,self.c,1010)["ray"]),1.)

    def test_clock_mismatch(self):
        self.assertEqual(observe(self.p,self.c,1010,clock="board")["status"],"unmatched_clock")

    def test_max_age_inclusive(self):
        self.assertEqual(observe(self.p,self.c,1080)["status"],"ok")
        self.assertEqual(observe(self.p,self.c,1081)["status"],"stale")

    def test_arrival_later_than_evaluation(self):
        self.assertEqual(observe(self.p,self.c,1005)["status"],"invalid_time")

    def test_height_width_edges(self):
        for uv in [(640,240),(300,480),(-1,0),(nan,240)]:
            self.assertEqual(observe(replace(self.p,uv=uv),self.c,1010)["status"],"unusable_pixel")

    def test_replacement_calibration(self):
        self.assertEqual(observe(self.p,replace(self.c,revision="x"),1010)["status"],"bad_metadata")

    def test_bad_focal(self):
        self.assertEqual(observe(self.p,replace(self.c,fx=0),1010)["status"],"bad_calibration")

    def test_base_heading_sign(self):
        a=demo()["base_bearing_deg"]
        self.assertAlmostEqual(a["level"],-11.3099,places=3)
        self.assertAlmostEqual(a["head_left_20"],8.6901,places=3)

    def test_gate_reasons(self):
        self.assertEqual(gate_case(),dict(right="ok",hidden="no_detection",cached="stale",
            mirrored_metadata="bad_metadata",new_zoom="bad_metadata",outside="unusable_pixel",
            clock_reset="unmatched_clock"))

if __name__=="__main__": unittest.main()
