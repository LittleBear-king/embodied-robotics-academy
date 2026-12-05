from fractions import Fraction
from itertools import combinations_with_replacement, product
import unittest
from paper_batch import AFTER, BASE, TOL, compare, difference, exchange, overall, per_scene, verdict

class Audit(unittest.TestCase):
    def test_synthetic_cases(self):
        self.assertEqual([overall(per_scene(BASE[k],TOL[k]).values()) for k in ("A","B")],
                         ["pass","pass"])
        self.assertEqual(compare(BASE["A"],BASE["B"]),dict(center="pass",left="unknown",right="pass"))
        self.assertEqual(exchange("A","B","kb",True,True,AFTER["B"],BASE["B"]),("pass","pass","pass"))
        self.assertEqual(exchange("B","A","ka",True,True,AFTER["A"],BASE["A"]),("fail","fail","unknown"))

    def test_finite_worlds(self):
        spans = tuple(combinations_with_replacement(range(-2,3),2))
        for a,b in product(spans, repeat=2):
            worlds = {x-y for x in range(a[0],a[1]+1) for y in range(b[0],b[1]+1)}
            got = difference(a,b)
            self.assertEqual(set(range(got[0],got[1]+1)), worlds)
            for lohi in spans:
                allowed=set(range(lohi[0],lohi[1]+1))
                expected = {frozenset((True,)):"pass",frozenset((False,)):"fail",
                            frozenset((True,False)):"unknown"}
                self.assertEqual(verdict(got,lohi),expected[frozenset(v in allowed for v in worlds)])

    def test_gates_and_absence(self):
        self.assertEqual(exchange("A","B","ka",True,True,AFTER["B"],BASE["B"])[0],"no-rule")
        self.assertEqual(exchange("A","B","kb",None,True,AFTER["B"],BASE["B"])[0],"evidence-open")
        self.assertEqual(exchange("A","B","kb",True,False,AFTER["B"],BASE["B"])[0],"evidence-open")
        self.assertEqual(exchange("A","B","kb",True,True,{},BASE["B"]),("unknown","unknown","unknown"))
        self.assertEqual(verdict(None,(-3,3)),"unknown")
        self.assertEqual(verdict((Fraction(3),Fraction(7,2)),(-3,3)),"unknown")
        self.assertEqual(verdict((3,3),(-3,3)),"pass")
        with self.assertRaises(ValueError): verdict((2,1),(-3,3))
        with self.assertRaises(ValueError): verdict((True,2),(-3,3))
        with self.assertRaises(ValueError): per_scene({"middle":(0,1)},(-3,3))
