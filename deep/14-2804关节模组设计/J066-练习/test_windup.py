from fractions import Fraction as F
from unittest import TestCase
from windup import Row, simulate


class ReleaseTests(TestCase):
    def test_independent_recovery_memory_expected(self):
        trace = [Row(F(1), "paper_derated")]*4 + [Row(F(0), "paper_normal")]
        a = simulate(trace, conditional=False)
        b = simulate(trace, conditional=True)
        self.assertEqual([x[1] for x in a[:4]], [F(1,2)]*4)
        self.assertEqual([x[1] for x in b[:4]], [F(1,2)]*4)
        self.assertEqual(a[-1], (F(2),F(2),F(2),"within"))
        self.assertEqual(b[-1], (F(0),F(0),F(0),"within"))

    def test_opposing_error_can_unwind_in_derated_context(self):
        normal = [Row(F(1), "paper_normal")]*3
        change = Row(F(-1,4), "paper_derated")
        out = simulate(normal+[change], conditional=True)
        self.assertEqual(out[-1], (F(5,4), F(1,2), F(11,8), "limited"))

    def test_sign_symmetry(self):
        q = simulate([Row(F(-1), "paper_derated")]*4, conditional=True)
        self.assertEqual([item[1] for item in q], [F(-1,2)]*4)
        self.assertTrue(all(item[2] == 0 for item in q))

    def test_unknown_is_not_nominal_and_preserves_diagnostic_memory(self):
        q = simulate([Row(F(1),"paper_normal"),Row(F(1),"unknown")],conditional=True)
        self.assertEqual(q[-1], (None,None,F(1,2),"unqualified_thermal_context"))

    def test_equality_behavior_declared_not_a_safety_rule(self):
        self.assertEqual(simulate([Row(F(1,2),"paper_derated")],conditional=True)[0],
                         (F(1,2),F(1,2),F(1,4),"within"))

    def test_invalid_error_record_refused(self):
        with self.assertRaises(ValueError):
            simulate([Row(1.0,"paper_normal")], conditional=True)
