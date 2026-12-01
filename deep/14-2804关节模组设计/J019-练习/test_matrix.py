import unittest
from fractions import Fraction as F
from matrix import Check, Evidence, assess, gate, project, EXAMPLE, REQUIREMENTS


class MatrixTests(unittest.TestCase):
    def test_wrong_reference_plane_and_missing(self):
        self.assertIs(gate(REQUIREMENTS["run"], None), Check.UNKNOWN)
        e = Evidence(F(10), F(20), "roller/motor", "walk-hot")
        self.assertIs(gate(REQUIREMENTS["run"], e), Check.UNKNOWN)

    def test_wrong_condition_not_accepted(self):
        e = Evidence(F(10), F(20), "joint", "walk-cold")
        self.assertIs(gate(REQUIREMENTS["run"], e), Check.UNKNOWN)

    def test_inclusive_bound_and_uncertainty(self):
        e = Evidence(F("0.30"), F("0.35"), "joint", "walk-hot")
        self.assertIs(gate(REQUIREMENTS["run"], e), Check.PASS)
        e = Evidence(F("0.28"), F("0.32"), "joint", "walk-hot")
        self.assertIs(gate(REQUIREMENTS["run"], e), Check.UNKNOWN)
        e = Evidence(F("0.21"), F("0.29"), "joint", "walk-hot")
        self.assertIs(gate(REQUIREMENTS["run"], e), Check.FAIL)

    def test_global_gate_preserves_unknown_and_fail(self):
        a = assess(EXAMPLE["A"])
        b = assess(EXAMPLE["B"])
        c = assess(EXAMPLE["C"])
        self.assertEqual([a[0], b[0], c[0]], [Check.UNKNOWN, Check.UNKNOWN, Check.FAIL])
        self.assertIs(a[1]["hold"], Check.UNKNOWN)
        self.assertIs(b[1]["run"], Check.UNKNOWN)
        self.assertIs(c[1]["speed"], Check.FAIL)
        self.assertIs(c[1]["hold"], Check.UNKNOWN)

    def test_projection_does_not_borrow_efficiency_for_hold(self):
        self.assertEqual(project(F("0.08"), F("0.1"), 5, F("0.7"), F("0.8")),
                         (F("0.28"), F("0.4")))
        with self.assertRaises(ValueError):
            project(F("0.08"), F("0.1"), 5, F("0.7"), F("0.8"), quadrant="hold")

    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            Evidence(F(2), F(1), "joint", "walk-hot")


if __name__ == "__main__":
    unittest.main()
