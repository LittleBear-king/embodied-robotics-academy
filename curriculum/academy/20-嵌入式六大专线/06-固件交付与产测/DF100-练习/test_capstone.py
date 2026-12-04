from dataclasses import replace
from itertools import product
import unittest
from capstone import Card, assess

def full():
    return tuple(Card(i,"paper-duck","capstone-a",f"w{i}","reviewed")
                 for i in range(90,100))

class Capstone(unittest.TestCase):
    def test_independent_subsets(self):
        for bits in product((False,True),repeat=10):
            rows=[r for r,take in zip(full(),bits) if take]
            out=assess(rows)
            self.assertEqual(out.missing,tuple(i for i,take in
                             enumerate(bits,90) if not take))
            self.assertEqual(out.paper,"packet-ready" if all(bits) else "hold")
            self.assertIsNone(out.physical_evidence)
            self.assertIsNone(out.production_approval)

    def test_open_vs_fail(self):
        rows=list(full())
        rows[3]=replace(rows[3],result="unresolved")
        rows[6]=replace(rows[6],result="negative")
        out=assess(reversed(rows))
        self.assertEqual((out.paper,out.open_items,out.negative),
                         ("hold",(93,),(96,)))
        self.assertIsNone(out.production_approval)

    def test_boundaries(self):
        rows=full()
        self.assertEqual(assess(rows*2),assess(rows))
        for bad in (replace(rows[1],trial="old"),replace(rows[1],unit="other")):
            self.assertEqual(assess((bad,*rows[:1],*rows[2:])).missing,(91,))
        for bad in (replace(rows[1],witness=rows[0].witness),
                    replace(rows[1],result="passed-live"),
                    replace(rows[1],stage=89),replace(rows[1],witness="")):
            with self.assertRaises(ValueError):
                assess((rows[0],bad,*rows[2:]))
        with self.assertRaises(ValueError):
            assess((*rows,replace(rows[1],result="negative")))
