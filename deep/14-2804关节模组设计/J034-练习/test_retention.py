import unittest
from dataclasses import replace
from fractions import Fraction as Q
from retention import FIXTURE, FWD, REV, audit, edge, independently_balance


class RetentionTest(unittest.TestCase):
    def test_sign_and_travel(self):
        r,s=audit(200),audit(-200)
        self.assertEqual((r["status"],r["gap_um"],r["elastic_um"],r["signed_travel_um"]),
                         ("within_toy_stroke",4,Q("2.4"),Q("6.4")))
        self.assertEqual((s["status"],s["gap_um"],s["elastic_um"],s["signed_travel_um"]),
                         ("beyond_toy_stroke",17,Q("4.6"),Q("-21.6")))
        self.assertEqual(audit(-200,travel_um=Q("21.6"))["status"],"within_toy_stroke")

    def test_independent_nodal_ledger(self):
        for p in (200,-200):
            r=audit(p)
            rows=r["edge_forces"]
            balances=independently_balance(p,-p,rows)
            self.assertTrue(all(x==0 for x in balances.values()))
            broken=independently_balance(p,-p,rows[:1]+rows[2:])
            self.assertEqual(sum(broken.values()),0)
            self.assertTrue(any(x!=0 for x in broken.values()))

    def test_direction_participation_and_unverified_lock(self):
        alternate=tuple(replace(e,engaged_evidence=False) if e.tag=="verified-lock-interface" else e for e in REV)
        model={1:FWD,-1:alternate}
        self.assertEqual(audit(-200,model)["status"],"no_evidenced_route")
        self.assertEqual(audit(200,model),audit(200))

    def test_parallel_route_not_equal_split(self):
        secondary=edge("fictional-bypass","shaft","housing",0,".002")
        self.assertEqual(audit(200,{1:FWD+(secondary,),-1:REV})["status"],"needs_branch_compatibility")

    def test_single_interface_change_is_direction_specific(self):
        r=tuple(replace(e,gap_um=Q(4)) if e.tag=="cap-seat" else e for e in REV)
        self.assertEqual(audit(-200,{1:FWD,-1:r})["signed_travel_um"],Q("-19.6"))
        self.assertEqual(audit(-200,{1:FWD,-1:r})["status"],"within_toy_stroke")

    def test_invalid_inputs_and_zero(self):
        self.assertEqual(audit(0)["status"],"zero_load_path_undetermined")
        for bad in (FWD+(FWD[0],), (replace(FWD[0],gap_um=Q(-1)),)+FWD[1:],
                    FWD+(edge("loop","housing","inner",0,0),)):
            with self.assertRaises(ValueError):
                audit(200,{1:bad,-1:REV})
