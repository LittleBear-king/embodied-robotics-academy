import unittest
import json
from guards import replay
from fixtures import RECORDS


class GuardTest(unittest.TestCase):
    def data(self):
        return json.loads(RECORDS)

    def test_dwell_exact_and_scope_never_promoted(self):
        y=replay(self.data()["sustained"])
        self.assertIsNone(y["samples"][2]["request_for_review"])
        self.assertEqual(y["samples"][3]["request_for_review"],"paper_suspected_stall_pattern")
        self.assertTrue(y["samples"][-1]["recorded_ack"])
        self.assertFalse(y["physical_shutdown_proved"])
        self.assertFalse(y["physical_stall_proved"])
        self.assertFalse(y["continuous_rating_from_this"])

    def test_short_blip_and_no_effort_are_distinct(self):
        x=self.data()
        self.assertIsNone(replay(x["transient"])["first_reason"])
        self.assertIsNone(replay(x["zero_request"])["first_reason"])
        self.assertIsNone(replay(x["low_effort"])["first_reason"])

    def test_negative_direction_is_also_observed(self):
        rows=self.data()["sustained"]
        for row in rows:
            for key in ("request","velocity","effort"):
                row[key]*=-1
        self.assertEqual(replay(rows)["first_reason"],"paper_suspected_stall_pattern")

    def test_stale_readings_do_not_prove_a_stall(self):
        y=replay(self.data()["stale"])
        self.assertEqual(y["first_reason"],"invalid_observations")
        self.assertFalse(y["physical_stall_proved"])

    def test_missing_interval_is_not_sustained_evidence(self):
        x=self.data()["sustained"]
        del x[1]
        self.assertEqual(replay(x)["first_reason"],"invalid_observations")

    def test_bad_tick_or_ack(self):
        for field,x in (("t_ms",0),("stop_ack",1),("effort",float("nan"))):
            data=self.data()["sustained"]
            data[1][field]=x
            with self.assertRaises(ValueError):
                replay(data)
