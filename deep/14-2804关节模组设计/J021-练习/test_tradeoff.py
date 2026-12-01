import unittest
from fractions import Fraction as F
from tradeoff import CASES, CHOICES, energy, viable, frontier, check, reflected


class TradeoffTests(unittest.TestCase):
    def test_application_changes_winner(self):
        self.assertEqual({k: viable(v) for k, v in CASES.items()}, {
            "adaptive": ("belt",), "compact": ("gear",),
            "transparent": ("direct",), "conflicting": (),
        })

    def test_unknown_does_not_win(self):
        d = dict(CHOICES["direct"], reverse_start=None)
        self.assertEqual(check(d, CASES["transparent"])["reverse_start"], "unknown")

    def test_equal_boundary_is_pass(self):
        self.assertEqual(check(CHOICES["belt"], dict(CASES["adaptive"], width=F(44)))["width"], "pass")

    def test_every_real_tradeoff_on_frontier(self):
        self.assertEqual(frontier(CHOICES), ("direct", "belt", "gear"))
        extra = dict(CHOICES, worse=dict(CHOICES["direct"], width=F(65)))
        self.assertEqual(frontier(extra), ("direct", "belt", "gear"))

    def test_energy_only_positive_drive(self):
        self.assertEqual(energy(F(4), F(".8")), F(5))
        with self.assertRaises(ValueError):
            energy(F(-4), F(".8"))

    def test_reflected_inertia_has_square_ratio(self):
        self.assertEqual(reflected(F(2), 4), F(32))
        with self.assertRaises(ValueError):
            reflected(F(2), 0)


if __name__ == "__main__":
    unittest.main()
