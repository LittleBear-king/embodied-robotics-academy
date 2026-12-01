from math import pi, sqrt
from unittest import TestCase
from frames import clarke, inverse, park, paper_torque


class FramesTest(TestCase):
    def test_hand_worked_q_directions(self):
        v = (0, sqrt(3), -sqrt(3))
        self.assertAlmostEqual(paper_torque(*park(*clarke(v), 0)), 0.6)
        self.assertAlmostEqual(paper_torque(*park(*clarke((v[0], v[2], v[1])), 0)), -0.6)
        self.assertAlmostEqual(paper_torque(*park(*clarke(v), pi)), -0.6)

    def test_quarter_turn_cross_product_geometric_reference(self):
        d, q = park(*clarke((-2,1,1)), pi/2)
        self.assertAlmostEqual(d, 0)
        self.assertAlmostEqual(q, 2)
        self.assertAlmostEqual(paper_torque(d,q), 0.6)

    def test_inverse_round_trip(self):
        for abc in ((2,-1,-1), (3,-2,-1), (0,2,-2)):
            for angle in (0, pi/4, 3*pi/2, 2*pi):
                rekon = inverse(*park(*clarke(abc), angle), angle)
                for a,b in zip(abc, rekon):
                    self.assertAlmostEqual(a,b)

    def test_amplitude_invariant_clarke_power_factor(self):
        v, i = (3, -1, -2), (2, 5, -7)
        raw_power = sum(a*b for a,b in zip(v,i))
        for t in (0, pi/3, -pi/4):
            vdq, idq = park(*clarke(v), t), park(*clarke(i), t)
            self.assertAlmostEqual(raw_power, 1.5*sum(a*b for a,b in zip(vdq,idq)))

    def test_zero_sequence_not_silently_erased(self):
        with self.assertRaises(ValueError):
            clarke((1, 2, 3))

    def test_nonfinite_inputs_rejected(self):
        with self.assertRaises(ValueError):
            park(0, 1, float('nan'))
