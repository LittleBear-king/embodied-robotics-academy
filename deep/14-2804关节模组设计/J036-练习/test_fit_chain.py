from dataclasses import replace
from fractions import Fraction as Q
from itertools import product
from math import atan,degrees,hypot
import unittest
from fit_chain import HOLE,SHAFT,START,END,audit,diameter_stack,pair_axis


class ChainTest(unittest.TestCase):
    def test_interval_corner_independent(self):
        q=[h-s for h,s in product(HOLE,SHAFT)]
        self.assertEqual(diameter_stack(),(Q(".008"),Q(".032")))
        self.assertEqual(diameter_stack(),(min(q),max(q)))

    def test_diameters_pass_but_local_x_not(self):
        report=audit()["sections"]
        p=report[1][0]
        self.assertEqual(p["walls_mm"],(Q(".017"),Q("-.003")))
        self.assertEqual(p["center_offset_mm"],Q(".010"))
        self.assertEqual(p["concentric_radial_mm"],Q(".007"))
        self.assertEqual(p["interval_mm"],(Q("-.005"),Q("-.001")))
        self.assertEqual(p["status"],"negative_witness")
        self.assertEqual([r["status"] for s in report for r in s],
                         ["positive_witness","positive_witness","negative_witness","positive_witness"])
        for i in [r for s in report for r in s]:
            self.assertTrue(HOLE[0]<=i["hole_width_mm"]<=HOLE[1] and SHAFT[0]<=i["shaft_width_mm"]<=SHAFT[1])

    def test_witness_uncertainty_by_corner_model(self):
        pad=Q(".002")
        p=pair_axis(END.hole_x,END.shaft_x,pad)
        uv=[]
        for i,j,k,l in product((-pad,pad),repeat=4):
            a,b=END.hole_x; c,d=END.shaft_x
            uv.append(min((c+k)-(a+i),(b+j)-(d+l)))
        self.assertEqual(p["interval_mm"],(min(uv),max(uv)))
        self.assertEqual(p["status"],"unresolved_boundary")

    def test_common_axial_and_transverse_datum_translation(self):
        def shift(s):
            return replace(s,z_mm=s.z_mm+10,
                           **{k:tuple(x+7 for x in getattr(s,k)) for k in ("hole_x","hole_y","shaft_x","shaft_y")})
        self.assertEqual(audit((shift(START),shift(END))),audit())

    def test_measured_center_drift_and_angle(self):
        r=audit()
        expected=(Q(".007")/40,Q(".005")/40)
        self.assertEqual(r["relative_center_gradient"],expected)
        self.assertAlmostEqual(r["relative_slope_angle_deg"],degrees(atan(hypot(*expected))))

    def test_reject_mixed_reference_and_geometry(self):
        for a,b in ((START,replace(END,frame="more convenient zero")),(END,START),(START,replace(END,hole_y=END.hole_y[::-1]))):
            with self.assertRaises(ValueError):
                audit((a,b))
