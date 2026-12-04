from itertools import product
import unittest
from model import cases, verdict

class Verify(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),10)
        for n,a,b in rows:
            with self.subTest(case=n):
                self.assertEqual(a,b)
    def test_declared_dependency_cones(self):
        cones={"base":{"base","tool","compile","note","pack"},
               "lock":{"tool","compile","pack"},"source":{"compile","pack"},
               "recipe":{"compile","pack"},"note":{"note","pack"}}
        base=dict.fromkeys(cones,"old")
        for bits in product((False,True),repeat=5):
            change={k:"new" for k,b in zip(cones,bits) if b}
            expected=set().union(*(cones[k] for k in change))
            self.assertEqual(set(verdict(base,change,[])["miss"]),expected)
    def test_every_single_absence(self):
        base=dict.fromkeys(("base","lock","source","recipe","note"),"old")
        for step in ("base","tool","compile","note","pack"):
            self.assertEqual(verdict(base,{},[step]),
                             dict(miss=[step], causes={step:["absent"]},visible={}))
