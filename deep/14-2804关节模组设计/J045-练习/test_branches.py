from fractions import Fraction as F
from unittest import TestCase

from branches import assess


def case(center, width, phase=F(1, 4), error=F(0), witness_session="A"):
    return assess(phase, error, center, width,
                  phase_session="A", witness_session=witness_session)


class BranchTest(TestCase):
    def test_exhaustive_forward_substitution_grid(self):
        for phase_num in range(17):
            phase = F(phase_num, 17)
            forward_hits = tuple(F(j, 68) for j in range(68)
                                 if (4 * F(j, 68)) % 1 == phase)
            self.assertEqual(case(F(0), F(1, 2), phase)[1], forward_hits)

    def test_unique_no_candidate_and_exact_closed_boundary(self):
        self.assertEqual(case(F(5, 16), F(1, 32)), ("one_branch", (F(5, 16),)))
        self.assertEqual(case(F(3, 16), F(1, 32)), ("inconsistent", ()))
        self.assertEqual(case(F(3, 16), F(1, 8)), ("ambiguous", (F(1, 16), F(5, 16))))

    def test_witness_wrap(self):
        self.assertEqual(case(F(63, 64), F(5, 64)), ("one_branch", (F(1, 16),)))

    def test_phase_wrap_and_uncertainty_band_expand(self):
        self.assertEqual(case(F(0), F(0), phase=F(63, 64))[0], "inconsistent")
        self.assertEqual(case(F(0), F(0), phase=F(63, 64), error=F(1, 64)),
                         ("one_branch", (F(255, 256),)))
        self.assertEqual(case(F(1, 8), F(3, 16), error=F(0))[1],
                         (F(1, 16), F(5, 16)))

    def test_invalid_evidence_is_not_inconsistent_valid_data(self):
        for center, width, phase, error, session in [
            (F(0), F(1, 10), F(1, 4), F(0), "B"),
            (F(0), F(-1, 10), F(1, 4), F(0), "A"),
            (F(0), F(1, 10), 0.25, F(0), "A"),
            (F(0), F(1, 10), F(1), F(0), "A"),
            (F(0), F(1, 10), F(1, 4), F(1, 2), "A"),
        ]:
            self.assertEqual(case(center, width, phase, error, session),
                             ("evidence_invalid", ()))

    def test_nearest_not_valid_substitution_for_intersection(self):
        state, branches = case(F(1, 8), F(1, 5))
        self.assertEqual(state, "ambiguous")
        self.assertEqual(branches, (F(1, 16), F(5, 16)))
        self.assertLess(abs(F(1, 16)-F(1, 8)), abs(F(5, 16)-F(1, 8)))
