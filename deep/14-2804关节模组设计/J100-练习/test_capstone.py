import json
import unittest
from fixtures import DOC
from capstone import defend


class CapstoneTest(unittest.TestCase):
    def data(self):
        return json.loads(DOC)

    def test_six_domains_and_independent_arithmetic(self):
        a=defend(self.data())
        d=a["domains"]
        self.assertEqual(len(d),6)
        self.assertAlmostEqual(d["mechanical"]["moment_nm"],1.2,12)
        self.assertAlmostEqual(d["electrical"]["input_j"],3,12)
        self.assertEqual(d["firmware"]["age_tick"],7)
        self.assertAlmostEqual(d["simulation"]["signed_power_w"],-.3,12)
        self.assertAlmostEqual(d["bench"]["interval_low"],.07,12)
        self.assertEqual(d["production"]["not_observed"],5)

    def test_correct_refusal_is_not_release(self):
        a=defend(self.data())
        self.assertEqual(a["paper_defense"],"reconciled")
        self.assertEqual(a["domains"]["production"]["state"],"paper_batch_unproved")
        self.assertEqual(a["physical_product"],"not_validated")
        self.assertFalse(a["production_release"])

    def test_wrong_sign_and_stale_logs_isolated(self):
        d=self.data()
        d["sections"]["simulation"]["speed_rad_s"]*=-1
        d["sections"]["firmware"]["read_tick"]=111
        a=defend(d)
        self.assertEqual(a["discrepancies"],["firmware","simulation"])

    def test_unresolved_error_interval_is_distinct(self):
        d=self.data()
        d["sections"]["bench"]["bound"]=.12
        a=defend(d)
        self.assertEqual(a["domains"]["bench"]["state"],"paper_unresolved")
        self.assertEqual(a["discrepancies"],["bench"])

    def test_missing_scope_and_nonfinite_are_refused(self):
        for pair in (("drop",None),("scope","production"),("number",float("nan"))):
            d=self.data()
            if pair[0]=="drop":
                del d["sections"]["mechanical"]
            elif pair[0]=="scope":
                d["scope"]=pair[1]
            else:
                d["sections"]["electrical"]["voltage_v"]=pair[1]
            with self.assertRaises(ValueError):
                defend(d)

    def test_bad_production_denominator_not_reformatted_as_pass(self):
        d=self.data()
        d["sections"]["production"]["sample_mismatch"]=1
        self.assertEqual(defend(d)["domains"]["production"]["state"],"paper_known_sample_mismatch")
        d["sections"]["production"]["recognized"]=9
        with self.assertRaises(ValueError):
            defend(d)
