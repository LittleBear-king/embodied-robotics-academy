import json
import unittest
from fixtures import CASES
from gate import evaluate, middle_collision


class GateTest(unittest.TestCase):
    def packet(self):
        return json.loads(CASES)

    def find(self, packet, name):
        return next(row for row in packet["cases"] if row["name"]==name)

    def test_expected_evidence_and_physical_never_promoted(self):
        out=evaluate(self.packet())
        self.assertEqual(out["synthetic_suite"],"matched")
        self.assertEqual(out["real_robot"],"not_authorized")
        numbers={r["name"]:r for r in out["cases"]}
        self.assertAlmostEqual(numbers["direction"]["power"],-.12,12)
        self.assertEqual(numbers["thermal_history"]["heat_first_final"],24.5)
        self.assertEqual(numbers["thermal_history"]["heat_last_final"],29)
        self.assertEqual(numbers["middle_collision"]["state"],"blocked_intersection")
        self.assertEqual(numbers["middle_collision"]["witness_degrees"],30)
        self.assertEqual(numbers["missing_evidence"]["state"],"blocked_missing_evidence")

    def test_mutated_direction_is_regression(self):
        p=self.packet()
        self.find(p,"direction")["input"]["ratio"]=4
        self.assertEqual(evaluate(p)["synthetic_suite"],"regression_detected")

    def test_no_proof_from_all_positive_samples(self):
        self.assertEqual(middle_collision(dict(endpoint_1=.31,middle=.1,endpoint_2=.31)),
                         {"state":"blocked_no_continuous_proof"})
        p=self.packet()
        self.find(p,"middle_collision")["input"]["middle"]=.1
        self.assertEqual(evaluate(p)["synthetic_suite"],"regression_detected")

    def test_required_cases_and_stable_order(self):
        p=self.packet()
        p["cases"].reverse()
        self.assertEqual(evaluate(p),evaluate(self.packet()))
        p["cases"].pop()
        with self.assertRaises(ValueError):
            evaluate(p)
        p=self.packet()
        p["cases"][-1]=p["cases"][0]
        with self.assertRaises(ValueError):
            evaluate(p)

    def test_reject_promotion(self):
        p=self.packet()
        self.find(p,"missing_evidence")["input"]["real_hardware_evidence"]=True
        with self.assertRaisesRegex(ValueError,"authorization"):
            evaluate(p)
        p=self.packet()
        p["scope"]="physical"
        with self.assertRaisesRegex(ValueError,"scope"):
            evaluate(p)

    def test_wrong_thermal_reference_and_nonfinite(self):
        p=self.packet()
        self.find(p,"thermal_history")["expected"]["heat_last_final"]=24.5
        self.assertEqual(evaluate(p)["synthetic_suite"],"regression_detected")
        self.find(p,"thermal_history")["input"]["heat_power"]=float("nan")
        with self.assertRaises(ValueError):
            evaluate(p)
