from copy import deepcopy
from fractions import Fraction as F
from itertools import permutations,product
import json
import unittest
from review import CASE,fixed_scope_bounds,gate,report,score


def direct_weight_formula(x):
    # Replicate each ramp block twice so its task has the same total mass as floor.
    return F(12+2*(-2)+2*x,8)


class Verify(unittest.TestCase):
    def setUp(self):
        self.raw=CASE.read_bytes()
        self.case=json.loads(self.raw)

    def test_hand_score_and_gate(self):
        out=report(self.raw)
        self.assertEqual(out["input_sha256"],"1a27a29607fc5a3147ae539377eda3fb3833cf65df37703b695d7749054a5ed6")
        self.assertEqual(out["effects"],{
            "complete|equal_task":"-1","complete|flat":"1/3","legacy|equal_task":"1/2",
            "legacy|flat":"2","new_contract|equal_task":"1/2","new_contract|flat":"4/3"})
        self.assertEqual(out["gate_baseline_contract"],("reject",("r2",),()))
        self.assertEqual(out["missing_scenario_gate"],("unknown",(),("r2",)))
        self.assertIsNone(out["missing_scenario_primary_score"])
        self.assertEqual(out["fixed_plan_blocks"],6)

    def test_missing_completion_independent_replicate(self):
        partial=deepcopy(self.case)
        del partial["blocks"]["r2"]
        ws=[]
        for x in range(-10,5):
            full=deepcopy(partial)
            full["blocks"]["r2"]={"a":9,"b":9+x,"a_pass":True,"b_pass":bool(x>=0)}
            direct=direct_weight_formula(x)
            self.assertEqual(score(full),direct)
            ws.append(direct)
        self.assertEqual(fixed_scope_bounds(partial),(min(ws),max(ws)))
        self.assertEqual((min(ws),max(ws)),(F(-3,2),F(2)))

    def test_formula_on_independent_grid(self):
        def algebra(a,b):
            return F(sum(a),2*len(a))+F(sum(b),2*len(b))
        count=0
        for xs in product((-1,0,2),repeat=6):
            case=deepcopy(self.case)
            for k,d in zip(case["blocks"],xs):
                case["blocks"][k]["b"]=case["blocks"][k]["a"]+d
            self.assertEqual(score(case),algebra(xs[:4],xs[4:]))
            count+=1
        self.assertEqual(count,729)

    def test_known_fail_stays_visible_and_permutation_invariant(self):
        for order in permutations(self.case["tasks"]["floor"]):
            case=deepcopy(self.case)
            case["tasks"]["floor"]=list(order)
            self.assertEqual(score(case),-1)
            self.assertEqual(gate(case),("reject",("r2",),()))
        case=deepcopy(self.case)
        del case["blocks"]["r1"]
        self.assertEqual(gate(case),("reject",("r2",),("r1",)))

    def test_wrong_contracts_rejected(self):
        for f in (
            lambda c:c["tasks"]["ramp"].append("f1"),
            lambda c:c["tasks"].update(empty=[]),
            lambda c:c["blocks"].update(outside=c["blocks"]["f1"]),
            lambda c:c["blocks"]["f1"].update(a_pass=1),
            lambda c:c["metric"].update(primary="flat"),
        ):
            case=deepcopy(self.case)
            f(case)
            with self.assertRaises(ValueError):
                score(case)

    def test_exact_raw_provenance_not_semantic_equivalence(self):
        alternate=(json.dumps(self.case,sort_keys=True)+"\n").encode()
        a,b=report(self.raw),report(alternate)
        self.assertNotEqual(a["input_sha256"],b["input_sha256"])
        self.assertEqual(a["effects"],b["effects"])
        self.assertEqual(a["gate_baseline_contract"],b["gate_baseline_contract"])


if __name__=="__main__":
    unittest.main()
