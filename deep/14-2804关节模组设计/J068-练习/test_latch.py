from dataclasses import replace
from unittest import TestCase
from latch import Record, replay


class LatchTests(TestCase):
    def test_independent_age_boundary_and_late_paper_fault(self):
        result = replay([Record(t, t==0, "paper_ok",True) for t in range(4)])
        self.assertEqual(result[2][0], "no_pending_paper_event")
        self.assertEqual(result[3][1], ("beat_not_current",))

    def test_voltage_independent_of_heartbeat_and_upstream(self):
        r = Record(0, True, "paper_low", True)
        self.assertEqual(replay([r]), replay([replace(r,upstream_requested=False)]))
        self.assertEqual(replay([r])[0][1], ("paper_undervoltage",))

    def test_early_review_does_not_clear_quiet_alone_does_not_clear(self):
        records = [Record(0, True, "paper_low"),
                   Record(1,True,"paper_ok", True, True),
                   Record(2,True,"paper_ok", True),
                   Record(3,True,"paper_ok", True),
                   Record(4,True,"paper_ok", True,True)]
        out = replay(records)
        self.assertEqual([r[0] for r in out], ["event_latched_in_paper"]+
                         ["await_paper_review"]*3+["paper_event_reviewed"])
        self.assertEqual(out[-1][2], ("paper_undervoltage",))

    def test_persistent_unknown_is_not_nominal(self):
        self.assertEqual(replay([Record(0,True,"unknown",True,True)])[0][1], ("source_unknown",))

    def test_new_fault_restarts_quiet_run(self):
        r = [Record(t,True,"paper_low" if t in (0,3) else "paper_ok", True,True)
             for t in range(6)]
        self.assertEqual(replay(r)[-1][0], "await_paper_review")

    def test_missing_grid_is_rejected_instead_of_assuming_quiet(self):
        with self.assertRaises(ValueError):
            replay([Record(0, True, "paper_ok"),Record(2, True, "paper_ok")])
