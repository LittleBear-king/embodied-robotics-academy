import unittest
from itertools import product
from model import assess,cards

class DestinationTests(unittest.TestCase):
    def test_baseline(self):
        r=assess(cards()["base"])
        self.assertEqual((r["status"],r["count"],r["boot"]),("pass",4,"not_tested"))
    def test_mutants(self):
        q={k:assess(v) for k,v in cards().items()}
        self.assertIn("alias_conflict",q["alias_conflict"]["issues"])
        self.assertIn("identity",q["wrong_image"]["issues"])
        self.assertIn("missing:images/lib",q["missing_image"]["issues"])
        self.assertIn("images/lib",q["no_readback"]["gaps"])
        self.assertIn("missing:dev/header",q["empty_dev"]["issues"])
        self.assertIn("forbidden:images/header",q["extra_header"]["issues"])
    def test_presence_completeness(self):
        b=cards()["base"]
        pairs=("host","dev","target","images")
        named=(b["rows"][0],b["rows"][1],b["rows"][3],b["rows"][4])
        for present,complete in product(product((0,1),repeat=4),repeat=2):
            idxs={i for i,v in enumerate(present) if v}
            coverage={i for i,v in enumerate(complete) if v}
            contradicted=coverage-idxs
            qualifies=len(idxs)==4 and 3 in coverage
            expected="reject" if contradicted else "pass" if qualifies else "unknown"
            r=assess(b|{"rows":[row for i,row in enumerate(named) if i in idxs],
                         "complete":dict(zip(pairs,complete))})
            self.assertEqual((r["status"],r["count"]),(expected,len(idxs)))
    def test_remove_redundant_alias(self):
        b=cards()["base"]
        self.assertEqual(assess(b),assess(b|{"rows":b["rows"][:2]+b["rows"][3:]}))
    def test_host_not_dev(self):
        b=cards()["base"]
        moved=["sysroot"]+b["rows"][0][1:]
        self.assertIn("missing:host/generator",assess(b|{"rows":[moved]+b["rows"][1:]})["issues"])
    def test_internal_same_name_is_not_identity(self):
        b=cards()["base"]
        row=b["rows"][-1][:]
        row[3]="other"
        self.assertIn("wrong:images/lib",assess(b|{"rows":b["rows"][:-1]+[row]})["issues"])
