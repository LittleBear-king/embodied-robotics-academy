import unittest
from itertools import product
from model import cases,inspect,merge

class SdkTests(unittest.TestCase):
    def test_reference(self):
        self.assertEqual(inspect(cases()["base"])["status"],"pass")
        self.assertEqual(inspect(cases()["base"])["real_board"],"not_tested")
    def test_variants(self):
        d={k:inspect(v)["status"] for k,v in cases().items()}
        self.assertEqual(d,dict(base="pass",wrong_host="reject",wrong_abi="reject",old_sdk="reject",
            wrong_board="reject",missing_runtime="reject",partial_runtime="unknown",no_build="unknown",
            wrong_build="reject",wrong_loader="reject",no_deployment="unknown"))
    def test_independent_runtime(self):
        b=cases()["base"]
        for a,q,c,loader in product((False,True),repeat=4):
            known=[x for x,f in zip(("c1","c2"),(a,q)) if f]
            expected=False if not loader else True if len(known)==2 else False if c else None
            r=inspect(b|{"root":b["root"]|{"features":known,"full":c,
                                           "loader":"load-a" if loader else "other"}})
            self.assertIs(r["gates"]["runtime"],expected)
    def test_independent_merge(self):
        no_conflict=set(product((True,None),repeat=6))
        for gates in product((True,False,None),repeat=6):
            expected="reject" if gates not in no_conflict else "pass" if gates==(True,)*6 else "unknown"
            self.assertEqual(merge(gates),expected)
    def test_sdk_dev_only(self):
        b=cases()["base"]
        r=inspect(b|{"root":None,"build":None,"deployment":None})
        self.assertEqual((r["gates"]["dev"],r["gates"]["runtime"],r["status"]),(True,None,"unknown"))
    def test_wrong_pair_not_hidden(self):
        b=cases()["base"]
        r=inspect(b|{"sdk":None,"root":b["root"]|{"baseline":"other"}})
        self.assertIs(r["gates"]["pair"],False)
        self.assertEqual(r["status"],"reject")
