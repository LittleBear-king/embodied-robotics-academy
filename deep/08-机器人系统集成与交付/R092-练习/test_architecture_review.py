import json
import unittest
from fixtures import PACK
from architecture_review import decide


class ArchitectureTest(unittest.TestCase):
    def data(self):
        return json.loads(PACK)

    def test_fastest_nominal_is_not_selected_if_degraded_fails(self):
        x=decide(self.data())
        self.assertEqual(x["status"],"study_layered")
        self.assertEqual(x["exclusions"]["central"],["one_task_pauses:latency","one_task_pauses:recovery"])
        self.assertFalse(x["real_deployment"])

    def test_both_fit_needs_tie_break_and_reverse_can_win(self):
        p=self.data()
        p["observations"][1]["central"]={"latency":20,"recovered":True}
        self.assertEqual(decide(p)["status"],"both_fit_need_declared_tie_break")
        p["observations"][2]["layered"]["latency"]=27
        self.assertEqual(decide(p)["status"],"study_central")

    def test_neither_is_a_real_option_when_both_fail(self):
        p=self.data()
        p["observations"][2]["layered"]["recovered"]=False
        self.assertEqual(decide(p)["status"],"pause_no_candidate")

    def test_do_not_suppress_missing_or_asymmetric_condition(self):
        p=self.data()
        p["observations"].pop()
        with self.assertRaises(ValueError):
            decide(p)
        p=self.data()
        del p["observations"][2]["central"]
        with self.assertRaises(ValueError):
            decide(p)

    def test_equality_policy_and_no_weakened_recovery(self):
        p=self.data()
        p["observations"][2]["layered"]["latency"]=25
        self.assertEqual(decide(p)["status"],"study_layered")
        p["contract"]["require_local_recovery"]=False
        with self.assertRaises(ValueError):
            decide(p)

    def test_nonpaper_scope_and_duplicate_scenario(self):
        p=self.data()
        p["scope"]="deployment"
        with self.assertRaises(ValueError):
            decide(p)
        p=self.data()
        p["observations"].append(p["observations"][0])
        with self.assertRaises(ValueError):
            decide(p)
