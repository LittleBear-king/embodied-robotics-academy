from copy import deepcopy
from unittest import TestCase
from acceptance import check_trace, load, review, upper_budget


class AcceptanceTest(TestCase):
    def setUp(self):
        self.f = load()

    def test_fixture_matches_independent_sum_and_order(self):
        r = review(self.f["log"], self.f["session"], self.f["upper_ticks"], self.f["deadline_ticks"])
        self.assertEqual(r["log"], ("sequence_consistent_on_paper",))
        self.assertEqual(r["timing"], ("paper_margin", 10-2-3-2))
        self.assertEqual(r["firmware_and_device_release"], "not_evaluated")

    def test_logged_review_does_not_restore_position_immediately(self):
        rows = [r for r in self.f["log"] if r["event"] != 4]
        self.assertEqual(check_trace(rows, "A-paper"),
                         ("invalid_transition", "review_logged", "position_ready_on_paper"))

    def test_wrong_session_and_duplicate_order_rejected(self):
        log = deepcopy(self.f["log"])
        log[2]["session"] = "old"
        self.assertEqual(check_trace(log, "A-paper"), ("wrong_session",))
        log[2]["session"] = "A-paper"
        log[2]["event"] = 1
        self.assertEqual(check_trace(log, "A-paper"), ("event_order_unverified",))

    def test_budget_losing_margin_is_separate_from_trace(self):
        for deadline, expected in ((7,("paper_zero_margin",0)),(6,("paper_overrun",-1))):
            r = review(self.f["log"], "A-paper", self.f["upper_ticks"], deadline)
            self.assertEqual(r["timing"],expected)
            self.assertEqual(r["log"], ("sequence_consistent_on_paper",))

    def test_missing_or_bad_stage_not_zero_cost(self):
        for upper in ({"acquire":2,"compute":3}, {"acquire":2,"compute":-1,"archive":2}):
            self.assertEqual(upper_budget(upper,10), ("budget_unverified",None))

    def test_empty_and_not_unknown_initial_distinct(self):
        self.assertEqual(check_trace([], "A-paper"), ("no_log",))
        self.assertEqual(check_trace(self.f["log"][1:], "A-paper"), ("bad_initial_or_stage",))
