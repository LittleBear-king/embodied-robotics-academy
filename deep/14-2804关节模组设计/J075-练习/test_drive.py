import unittest
from fixtures import XML
from drive import expected, make_model, observe


class DriveTest(unittest.TestCase):
    def test_hand_math(self):
        self.assertEqual(expected(2, .5), (.3,-1.2,-2.0,-.6))
        self.assertEqual(expected(-2, .5), (-.3,1.2,-2.0,.6))
        with self.assertRaises(ValueError):
            expected(float("nan"), 0)

    def test_same_geometric_zero_as_j074(self):
        m = make_model(XML)
        z = observe(m, 0)
        for x, y in zip(z["probe"], (.002,.008,.004)):
            self.assertAlmostEqual(x, y, places=13)
        for x, y in zip(z["axis_parent_at_zero"], (-.6,0,.8)):
            self.assertAlmostEqual(x, y, places=13)
        plus = observe(m, 0, q=1e-5)["probe"]
        minus = observe(m, 0, q=-1e-5)["probe"]
        for p, n, deriv in zip(plus, minus, (-.004, 0, -.003)):
            self.assertAlmostEqual((p-n)/2e-5, deriv, places=10)

    def test_positive_negative_and_virtual_work(self):
        m = make_model(XML)
        for c in (-.2, 0, .2):
            for v in (-.1, .1):
                f, t, vact, p = expected(c, v)
                d = observe(m, c, qvel=v)
                for observed, oracle in ((d["force"], f), (d["tau"], t),
                    (d["length_velocity"], vact), (d["force"]*vact,p), (d["tau"]*v,p)):
                    self.assertAlmostEqual(observed, oracle, places=12)

    def test_force_ceiling_and_command_buffer(self):
        m = make_model(XML)
        for c in (-2, -.31, -.3, .3, .31, 2):
            self.assertAlmostEqual(abs(observe(m, c)["tau"]), 1.2, places=12)
            self.assertEqual(observe(m, c)["ctrl_buffer"], c)

    def test_isolate_control_limit_by_removing_force_limit(self):
        m = make_model(XML.replace('forcelimited="true"', 'forcelimited="false"'))
        self.assertAlmostEqual(observe(m, 2)["force"], .5, places=12)
        self.assertAlmostEqual(observe(m, -2)["tau"], 2, places=12)

    def test_flip_gear_not_kinematic_axis(self):
        n, p = make_model(XML), make_model(XML.replace('gear="-4"', 'gear="4"'))
        x, y = (observe(m,.2,q=.1,qvel=.1) for m in (n,p))
        self.assertEqual(x["probe"],y["probe"])
        self.assertEqual(x["axis_parent_at_zero"],y["axis_parent_at_zero"])
        self.assertAlmostEqual(x["tau"],-y["tau"],places=12)
        self.assertAlmostEqual(x["length_velocity"],-y["length_velocity"],places=12)
