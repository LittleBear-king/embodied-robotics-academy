import unittest
from copy import deepcopy
from fixture import ROWS
from fixture_review import outcome,audit


class FixtureReviewTest(unittest.TestCase):
    def test_uncertainty_in_negative_speed(self):
        self.assertEqual(outcome(ROWS[1]),("protected_stop",["speed_rads"]))

    def test_clean_stop_clean_cannot_reset(self):
        results=audit(ROWS)
        self.assertEqual([r["paper_state"] for r in results],["monitor_only","protected_stop","protected_stop"])
        self.assertEqual(results[-1]["why"],["manual_release_not_provided"])
        self.assertTrue(all(not r["physical_permit"] for r in results))

    def test_unknown_guard_and_stale(self):
        self.assertEqual(outcome(dict(ROWS[0],guard_record=False))[0],"refuse_unknown")
        self.assertEqual(outcome(dict(ROWS[0],now_ms=51))[0],"refuse_unknown")
        self.assertEqual(outcome(dict(ROWS[0],now_ms=-1))[0],"refuse_unknown")
        self.assertEqual(outcome(dict(ROWS[0],now_ms=50))[0],"monitor_only")

    def test_unsupported_or_nonfinite_measurement(self):
        for x in (None,float("nan"),True):
            r=deepcopy(ROWS[0])
            r["channels"]["fixture_force_n"]=x
            self.assertEqual(outcome(r),("refuse_unknown",["unknown_measurement"]))

    def test_independent_channels_keep_identity(self):
        r=deepcopy(ROWS[0])
        r["channels"].update(temp_c=44.6,torque_nm=-.96)
        self.assertEqual(outcome(r),("protected_stop",["temp_c","torque_nm"]))

    def test_geometric_guard_evidence_never_promotes_permission(self):
        r=deepcopy(ROWS[0])
        r["recovery_attempt"]=True
        self.assertEqual(audit([r])[0]["physical_permit"],False)
