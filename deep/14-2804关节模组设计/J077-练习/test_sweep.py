from math import pi, sqrt
import unittest
from sweep import points, nearest_distance, clearance, classify_cell, projected_torque, backdrive_bracket


class SweepTest(unittest.TestCase):
    def test_reference_geometry(self):
        base, elbow, tip = points(0,pi/6)
        self.assertEqual(base,(0.0,0.0))
        self.assertEqual(elbow,(2.0,0.0))
        self.assertAlmostEqual(tip[0],2+sqrt(3)/2,12)
        self.assertAlmostEqual(tip[1],.5,12)

    def test_point_clamps_to_capsule_ends(self):
        self.assertAlmostEqual(nearest_distance((2,1),(0,0),(1,0)),sqrt(2),12)
        self.assertEqual(nearest_distance((.5,1),(0,0),(1,0)),1)

    def test_safe_endpoints_miss_internal_intersection(self):
        self.assertGreater(clearance(0,0),.2)
        self.assertGreater(clearance(0,pi/3),.2)
        self.assertAlmostEqual(clearance(0,pi/6),-.19,12)
        self.assertEqual(classify_cell(0,pi/6,0,0)[0],"intersection_witness")

    def test_certification_and_inconclusive_cells(self):
        self.assertEqual(classify_cell(0,0,.02,.02)[0],"synthetic_cell_clear")
        self.assertEqual(classify_cell(0,0,.02,.6)[0],"unresolved")
        cell = classify_cell(0,0,.02,.02)[1]
        for i in range(-4,5):
            for j in range(-4,5):
                self.assertGreaterEqual(clearance(.005*i,.005*j),cell)

    def test_torque_sign_and_independent_virtual_work(self):
        q1,q2 = 0,pi/6
        x,y = projected_torque(q1,q2,0,1)
        self.assertAlmostEqual(x,2+sqrt(3)/2,12)
        self.assertAlmostEqual(y,sqrt(3)/2,12)
        self.assertEqual(projected_torque(q1,q2,0,-1),(-x,-y))
        h=1e-5
        for axis,torque in enumerate((x,y)):
            delta = [q1,q2]
            delta[axis] += h
            tip_plus = points(*delta)[2][1]
            delta[axis] -= 2*h
            tip_minus = points(*delta)[2][1]
            self.assertAlmostEqual((tip_plus-tip_minus)/(2*h),torque,9)

    def test_bracket_and_refusals(self):
        for tau in (.6,-.6):
            self.assertEqual(backdrive_bracket(tau,.7,.9),"paper_below_bracket")
        for tau in (.7,.8,.9,-.8):
            self.assertEqual(backdrive_bracket(tau,.7,.9),"paper_indeterminate")
        self.assertEqual(backdrive_bracket(-1,.7,.9),"paper_above_bracket")
        with self.assertRaises(ValueError):
            classify_cell(0,0,-.1,0)
        with self.assertRaises(ValueError):
            points(0,float('nan'))
