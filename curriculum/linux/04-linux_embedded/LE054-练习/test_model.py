import unittest
from itertools import product
from model import assess,merge,variants

class OverlayTests(unittest.TestCase):
    def test_reference(self):
        r=assess(variants()["base"])
        self.assertEqual(r["status"],"pass")
        self.assertEqual(r["history"]["panel"],[("package","base1"),("board","panel2")])
    def test_cases(self):
        self.assertEqual({k:assess(v)["why"] for k,v in variants().items()},
                         dict(base="matched",wrong_old="unauthorized",wrong_new="unauthorized",
                              same_takeover="unauthorized",wrong_image="foreign",absent="no_readback",
                              partial="partial",missing="missing",contradiction="conflict"))
    def test_independent_receipts(self):
        b=variants()["base"]
        truth=b["readback"]["content"]
        names=tuple(truth)
        for flags,complete,era in product(product((0,1,2),repeat=3),(True,False),("run-2","other")):
            seen={n:truth[n] if f==1 else "alien" for n,f in zip(names,flags) if f}
            should_reject=era!="run-2" or 2 in flags or complete and 0 in flags
            expected="reject" if should_reject else "pass" if complete else "unknown"
            self.assertEqual(assess(b|{"readback":{"full":complete,"content":seen,"era":era,
                                                    "image":"artifact-2"}})["status"],expected)
    def test_edge_oracle(self):
        approved={("panel","before","after")}
        edge=("panel","package","before","board","after")
        for dest,old,new,use in product(("panel","other"),("before","after"),("before","after"),(0,1)):
            expected=(dest,old,new) in approved and bool(use)
            actual=merge([(dest,"package",old),(dest,"board",new)],[edge] if use else [])[0]=="ok"
            self.assertEqual(actual,expected)
    def test_unspent(self):
        b=variants()["base"]
        r=[x for x in b["events"] if x[1]!="board"]
        self.assertEqual(merge(r,b["permit"])[0],"unused")
    def test_order(self):
        b=variants()["base"]
        rows=b["events"]
        self.assertEqual(merge([rows[-1]]+rows[:-1],b["permit"])[0],"order")
