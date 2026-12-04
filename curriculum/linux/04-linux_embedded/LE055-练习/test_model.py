import unittest
from itertools import product
from model import inspect,cases

class EvidenceTests(unittest.TestCase):
    def test_base(self):
        r=inspect(cases()["base"])
        self.assertEqual((r["status"],r["host"],r["legal"],r["expected"]),
                         ("pass","out_of_scope","not_assessed",2))
    def test_mutants(self):
        d={k:inspect(v)["status"] for k,v in cases().items()}
        self.assertEqual(d,dict(base="pass",missing_license="unknown",wrong_license="reject",
            old_members="reject",old_detail="reject",partial="unknown",absent_member="reject",
            host_found="reject",missing_origin="unknown",conflicting="reject"))
    def test_member_oracle(self):
        b=cases()["base"]
        names=("diag","lib","generator")
        for bits,complete in product(product((False,True),repeat=3),(False,True)):
            visible=[name for name,on in zip(names,bits) if on]
            universe=set(visible)
            missing={"diag","lib"}-universe
            difference=universe-{"diag","lib"}
            expected="reject" if difference or complete and missing else "pass" if complete else "unknown"
            self.assertEqual(inspect(b|{"members":b["members"]|{"full":complete,"names":visible}})["status"],
                             expected)
    def test_fields_oracle(self):
        b=cases()["base"]
        first,second=b["details"]
        fields=("version","origin","license")
        options=("same","missing","conflict")
        no_conflict=set(product(options[:2],repeat=3))
        for values in product(options,repeat=3):
            obs=second|{f:second[f] if mode=="same" else None if mode=="missing" else "alien"
                        for f,mode in zip(fields,values)}
            state="reject" if values not in no_conflict else "pass" if values==("same",)*3 else "unknown"
            outcome=inspect(b|{"details":[first,obs]})
            self.assertEqual((outcome["status"],outcome["expected"]),(state,2))
    def test_scope_is_part_of_identity(self):
        b=cases()["base"]
        self.assertEqual(inspect(b|{"members":b["members"]|{"scope":"host"}})["reason"],"foreign_members")
    def test_no_silent_row_drop(self):
        b=cases()["base"]
        d=inspect(b|{"details":b["details"][:1]})
        self.assertEqual(d["rows"]["lib"]["missing"],["license","origin","version"])
        self.assertEqual(d["expected"],2)
