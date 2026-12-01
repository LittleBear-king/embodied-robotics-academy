from unittest import TestCase
from windows import Event, bounds, eligible


class WindowTest(TestCase):
    def view(self, k, state):
        return bounds(Event("A", 100, k), identity="A", plateau=state)

    def test_independent_brute_force_extreme_jitter_matches_formula(self):
        for k in range(101):
            for plateau, settle_begin, settle_end in (("H", 6, k-6), ("L", k+6, 94)):
                allowed = [
                    n for n in range(101) if all(settle_begin <= n+j and n+j+4 <= settle_end
                                                  for j in (-2, -1, 0, 1, 2))
                ]
                reported = self.view(k, plateau)
                self.assertEqual(allowed, list(range(reported[0], reported[1]+1)) if reported else [])

    def test_exact_last_start_is_inclusive(self):
        self.assertEqual(self.view(20, "H"), (8, 8))
        self.assertEqual(self.view(19, "H"), None)
        self.assertTrue(eligible(8, [self.view(20, "H")]))
        self.assertFalse(eligible(9, [self.view(20, "H")]))

    def test_midpoint_not_valid_everywhere(self):
        self.assertTrue(eligible(43, [self.view(55, "H")]))
        self.assertFalse(eligible(43, [self.view(45, "H")]))

    def test_two_valid_windows_need_not_have_common_time(self):
        self.assertIsNotNone(self.view(50, "H"))
        self.assertIsNotNone(self.view(50, "L"))
        self.assertFalse(any(eligible(t, [self.view(50, "H"), self.view(50, "L")])
                             for t in range(101)))

    def test_contract_refuses_stale_or_nonsensical_event(self):
        for e in (Event("old", 100, 50), Event("A", 0, 0), Event("A", 100, 101)):
            with self.assertRaises(ValueError):
                bounds(e, identity="A", plateau="H")

    def test_pinned_plateau_uses_conservative_paper_edges_only(self):
        self.assertEqual(self.view(0, "H"), None)
        self.assertEqual(self.view(100, "L"), None)
        self.assertEqual(self.view(0, "L"), (8, 88))
        self.assertEqual(self.view(100, "H"), (8, 88))
