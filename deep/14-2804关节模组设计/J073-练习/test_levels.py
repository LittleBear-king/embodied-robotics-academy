from fractions import Fraction as F
from unittest import TestCase
from levels import PAIRS, compliant, contact_proxy, ideal


class LevelTests(TestCase):
    def test_ideal_paper_work_invariant(self):
        q, t = ideal(F(1, 2), F(1, 4), F(4))
        self.assertEqual((q, t), (F(1, 8), F(1)))
        self.assertEqual(q*t, F(1, 8))

    def test_in_clearance_no_torque_no_energy_not_rigid_motion(self):
        self.assertEqual(compliant(F(1, 40), F(1, 20), F(10)), (0, 0))

    def test_pair_count_and_share_need_not_be_equal(self):
        self.assertEqual(contact_proxy(F(3, 40), PAIRS)[0], (F(1, 4), 0))
        self.assertEqual(contact_proxy(F(1, 10), PAIRS)[0], (F(1, 2), 0))
        self.assertEqual(contact_proxy(F(3, 20), PAIRS)[0], (1, 1))

    def test_independent_piecewise_work_consistency(self):
        self.assertEqual(contact_proxy(F(3, 20), PAIRS)[1], F(3, 40))

    def test_sign_symmetry_does_not_change_stored_energy(self):
        pos = contact_proxy(F(3, 20), PAIRS)
        neg = contact_proxy(F(-3, 20), PAIRS)
        self.assertEqual(neg, (tuple(-t for t in pos[0]), pos[1]))

    def test_invalid_toy_inputs_refused(self):
        with self.assertRaises(ValueError):
            ideal(F(1), F(1), F(0))
        with self.assertRaises(ValueError):
            compliant(F(0), F(-1), F(10))
