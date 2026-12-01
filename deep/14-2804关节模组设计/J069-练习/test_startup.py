from dataclasses import replace
from fractions import Fraction as F
from unittest import TestCase
from startup_review import Evidence, Review


class StartupTest(TestCase):
    def setUp(self):
        self.r = Review("paper-A")
        self.e = Evidence()
        self.next_event = 0

    def evaluate(self, row):
        i = self.next_event
        self.next_event += 1
        return self.r.evaluate(replace(row, event=i, witness_event=i))

    def test_valid_looking_data_without_unique_position_not_eligible(self):
        for branches in ((), (F(1,16),F(5,16)), (F(1),), (0.2,)):
            self.assertEqual(self.evaluate(replace(self.e, branches=branches)), "paper_position_unverified")

    def test_present_old_session_cannot_count(self):
        self.assertEqual(self.evaluate(replace(self.e,session="paper-old")), "wrong_paper_session")
        self.assertEqual(self.evaluate(self.e), "paper_position_review_satisfied")

    def test_missing_calibration_or_sign_and_stale_witness_are_distinct(self):
        self.assertEqual(self.evaluate(replace(self.e,asset_matches=False)),
                         "paper_calibration_unqualified")
        self.assertEqual(self.evaluate(replace(self.e,direction_verified=False)),
                         "paper_calibration_unqualified")
        self.assertEqual(self.evaluate(replace(self.e,current_witness=False)),
                         "paper_position_unverified")

    def test_fault_takes_precedence_then_separate_requalification(self):
        self.assertEqual(self.evaluate(replace(self.e,fault_seen=True, independent_clear=True)),
                         "paper_event_pending")
        self.assertEqual(self.evaluate(self.e), "paper_event_pending")
        self.assertEqual(self.evaluate(replace(self.e,independent_clear=True)),
                         "paper_requalification_required")
        self.assertEqual(self.evaluate(replace(self.e,current_witness=False)),
                         "paper_position_unverified")
        self.assertEqual(self.evaluate(self.e), "paper_position_review_satisfied")

    def test_insufficient_supply_cannot_be_overridden_by_position(self):
        self.assertEqual(self.evaluate(replace(self.e,supply_ok=False)), "paper_event_pending")
        self.assertEqual(self.evaluate(self.e), "paper_event_pending")

    def test_new_model_not_same_as_reusing_old_observation(self):
        new = Review("paper-B")
        self.assertEqual(new.evaluate(self.e), "wrong_paper_session")
        self.assertEqual(new.evaluate(replace(self.e,session="paper-B",current_witness=False)),
                         "paper_position_unverified")

    def test_same_event_and_cached_witness_cannot_be_reused(self):
        fault = replace(self.e, fault_seen=True)
        self.assertEqual(self.r.evaluate(fault), "paper_event_pending")
        read = replace(self.e, event=1, witness_event=1, independent_clear=True)
        self.assertEqual(self.r.evaluate(read), "paper_requalification_required")
        self.assertEqual(self.r.evaluate(read), "paper_event_not_current")
        self.assertEqual(self.r.evaluate(replace(self.e, event=2, witness_event=1)),
                         "paper_position_unverified")
        self.assertEqual(self.r.evaluate(replace(self.e, event=3, witness_event=3)),
                         "paper_position_review_satisfied")
