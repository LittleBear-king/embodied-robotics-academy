import json
import unittest
from fixtures import HISTORY
from endurance_ledger import audit


class EnduranceTest(unittest.TestCase):
    def data(self):
        return json.loads(HISTORY)

    def test_full_exposure_zero_event_bound_is_not_zero(self):
        r=audit(self.data())["cycle"]
        self.assertEqual((r["entered"],r["completed"],r["failed"],r["censored"]),(4,4,0,0))
        self.assertAlmostEqual(r["zero_failure_conditional_upper"],1-.05**.25,12)

    def test_impact_risk_set_and_separate_units(self):
        r=audit(self.data())
        d=r["impact"]
        self.assertEqual(d["illustrative_steps"],[(2,3,1,0,2/3),(3,2,0,1,2/3),(5,1,0,0,2/3)])
        self.assertEqual(len({x["unit"] for x in r.values()}),3)
        self.assertIsNone(d["zero_failure_conditional_upper"])
        self.assertTrue(all(not y["physical_rating"] for y in r.values()))

    def test_censored_cannot_claim_bound(self):
        r=audit(self.data())["vibration"]
        self.assertEqual((r["entered"],r["completed"],r["censored"]),(2,1,1))
        self.assertIsNone(r["zero_failure_conditional_upper"])

    def test_tied_failure_uses_pre_time_risk(self):
        d=self.data()
        for r in d:
            if r["id"]=="D2":
                r["exposure"]=2
        x=audit(d)["impact"]["illustrative_steps"][0]
        self.assertEqual(x,(2,3,1,1,2/3))

    def test_duplicate_bad_exposure_and_wrong_horizon(self):
        base=self.data()
        with self.assertRaises(ValueError):
            audit(base+[base[0]])
        for key,x in (("exposure",99),("exposure",True),("mode","unknown"),("event","censored")):
            data=self.data()
            data[0][key]=x
            with self.assertRaises(ValueError):
                audit(data)

    def test_permutation_is_not_a_new_exposure(self):
        a=self.data()
        self.assertEqual(audit(a),audit(list(reversed(a))))
