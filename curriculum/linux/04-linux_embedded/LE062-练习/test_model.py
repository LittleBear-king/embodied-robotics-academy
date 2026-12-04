import json
from itertools import product
import unittest
from model import FIXTURE,retention,write_plan,report

D=json.loads(FIXTURE.read_text())
B=D["before"]

class PreservationTests(unittest.TestCase):
    def test_reference(self):
        events=report()["events"]
        self.assertEqual((events["reboot"]["root"],events["upgrade"]["root"]),("same","replaced"))
        self.assertTrue(events["upgrade"]["readable"])
        self.assertEqual(events["rollback"]["data"],"retained")
        self.assertIs(events["rollback"]["readable"],False)
        self.assertEqual(events["switch"]["data"],"outside_view")
    def test_missing_is_not_loss(self):
        r=report()["events"]
        for key in ("unknown_volume","unknown_commit"):
            self.assertEqual(r[key]["data"],"unknown")
            self.assertIsNone(r[key]["readable"])
    def test_independent_matrix(self):
        old=B
        valid={(True,k) for k in (True,False,None)}
        classed={(None,False):"unknown",(None,True):"unknown",
                 ("V2",False):"outside_view",("V2",True):"unknown"}
        for vol,committed,restore,allowed,fmt in product(
                (None,"V1","V2"),(True,False,None),(True,False),([],["f1"],None),("f1",None)):
            cfg=dict(root="A",volume=vol,committed=committed,restore=restore,reads=allowed,data_format=fmt)
            result=retention(old,cfg)
            if vol=="V1":
                lookup=None if fmt is None or allowed is None else bool(allowed)
                kept=(committed,lookup) in valid
                expected=("retained",lookup) if kept else ("unknown",None)
            else:
                expected=(classed[vol,restore],None)
            self.assertEqual((result["data"],result["readable"]),expected)
    def test_write_oracle(self):
        maybe=set(product((None,"data"),(None,"V1"),(True,None)))
        for a,v,r in product((None,"data","root","temp"),(None,"V1","V2"),(True,False,None)):
            k=(a,v,r)
            result="qualified_location" if k==("data","V1",True) else "unknown" if k in maybe else "reject"
            self.assertEqual(write_plan("V1",a,v,r),result)
    def test_no_physical_claim(self):
        self.assertEqual({v["durability"] for v in report()["events"].values()},{"not_tested"})
    def test_restore_claim_requires_other_evidence(self):
        result=retention(B,{"root":"B","volume":"V2","restore":True,"reads":["f1"]})
        self.assertEqual(result["data"],"unknown")
