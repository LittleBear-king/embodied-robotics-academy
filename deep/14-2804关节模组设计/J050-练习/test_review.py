from dataclasses import replace
from fractions import Fraction as F
from unittest import TestCase
from review import A, B, P, W, review


class FeedbackTest(TestCase):
    def test_before_and_after_different_positions_same_phase(self):
        a = review(A, P, W, True)
        b = review(B, replace(P, identity=B),
                   replace(W, identity=B, center_turn=F(13, 16)), True)
        self.assertEqual(a, ('position_known_in_paper_model', (F(5, 16),)))
        self.assertEqual(b, ('position_known_in_paper_model', (F(13, 16),)))
        self.assertEqual((a[1][0]*4) % 1, (b[1][0]*4) % 1)

    def test_missing_witness_keeps_complete_candidates(self):
        verdict, options = review(B, replace(P, identity=B), None, True)
        self.assertEqual(verdict, 'no_witness')
        self.assertEqual(options, tuple(F(k, 16) for k in (1, 5, 9, 13)))

    def test_stale_or_dependent_witness_cannot_resolve(self):
        for witness in (W, replace(W, identity=replace(B, event=1)),
                        replace(W, identity=B, independent=False)):
            self.assertEqual(review(B, replace(P, identity=B), witness, True)[0],
                             'witness_unqualified')

    def test_old_asset_rejected_before_phase(self):
        self.assertEqual(review(A, P, W, False), ('asset_unverified', ()))
        self.assertEqual(review(A, replace(P, identity=replace(A, asset="old")), W, True),
                         ('asset_unverified', ()))

    def test_stale_phase_rejected_even_if_witness_fresh(self):
        self.assertEqual(review(A, replace(P, current=False), W, True),
                         ('phase_unqualified', ()))

    def test_zero_two_and_wrap_results(self):
        self.assertEqual(review(A, P, replace(W, center_turn=F(3, 16)), True),
                         ('inconsistent', ()))
        self.assertEqual(review(A, P, replace(W, center_turn=F(3, 16), halfwidth_turn=F(1, 8)), True),
                         ('ambiguous', (F(1, 16), F(5, 16))))
        self.assertEqual(review(A, P, replace(W, center_turn=F(63, 64), halfwidth_turn=F(5, 64)), True),
                         ('position_known_in_paper_model', (F(1, 16),)))
