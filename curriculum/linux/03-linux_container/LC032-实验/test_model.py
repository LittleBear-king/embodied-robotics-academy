from itertools import product
import unittest
from model import build,cases,lookup

class Tests(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),14)
        for n,a,b in rows:
            with self.subTest(case=n):
                self.assertEqual(a,b)

    def test_two_layer_ancestor_matrix(self):
        for top,bottom in product(("absent","dir","file"),repeat=2):
            def nodes(kind):
                return [] if kind=="absent" else [["/x",kind,"r"]]
            b=nodes(bottom)+([["/x/y","file","data"]] if bottom=="dir" else [])
            layers=build(dict(A=nodes(top),B=b))
            d=lookup(layers,["A","B"],"/x/y")
            expected="BLOCKED" if top=="file" or top=="absent" and bottom=="file" else (
                "file" if bottom=="dir" else "ABSENT")
            self.assertEqual(d[0],expected)

    def test_bad_inputs(self):
        layers=build(dict(K=[]))
        for order,path,error in [([],"/","ORDER"),(["K","K"],"/","ORDER"),
                                 (["K"],"/x/../y","PATH")]:
            with self.assertRaisesRegex(ValueError,error):
                lookup(layers,order,path)
        with self.assertRaisesRegex(ValueError,"PARENT"):
            build(dict(K=[["/x/y","file","v"]]))
