from dataclasses import replace
from fractions import Fraction as F
from unittest import TestCase
from offset import DEMO, Mark, candidates, review


class OffsetTests(TestCase):
    def test_independent_difference_and_holdout(self):
        self.assertEqual(DEMO[1].electric_turn-DEMO[0].electric_turn, F(1,8))
        self.assertEqual(review(DEMO[:3], DEMO[-1]), ("one_paper_convention", ((1, F(3,16)),)))

    def test_ambiguous_odd_half_rotation_alias(self):
        tie = (DEMO[0], Mark("tie", "paper", F(1,4), F(11,16)))
        self.assertEqual(candidates(tie, pairs=2, session="paper"), ((1,F(3,16)), (-1,F(3,16))))
        self.assertEqual(review(tie, DEMO[-1])[0], "ambiguous")

    def test_inverse_direction_and_wrap(self):
        fit = tuple(replace(row, electric_turn=e) for row, e in zip(DEMO, map(F, ("3/16","1/16","15/16","13/16"))))
        self.assertEqual(review(fit[:3], fit[-1]), ("one_paper_convention", ((-1,F(3,16)),)))

    def test_independent_holdout_failure_not_refit(self):
        self.assertEqual(review(DEMO[:3], replace(DEMO[-1], electric_turn=F(11,16)))[0],
                         "holdout_conflict")

    def test_wrong_session_dependent_and_reused_witness_refused(self):
        for row in (replace(DEMO[-1], session="old"), replace(DEMO[-1], independent=False), DEMO[0]):
            with self.assertRaises(ValueError):
                review(DEMO[:3], row)

    def test_internal_conflict_no_choice(self):
        rows = (DEMO[0], DEMO[1], replace(DEMO[2], electric_turn=F(0)))
        self.assertEqual(review(rows, DEMO[-1]), ("inconsistent", ()))
