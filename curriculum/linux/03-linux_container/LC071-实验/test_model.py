import itertools
import unittest
from model import load,examples,inspect

class Cases(unittest.TestCase):
    def test_fixed(self):
        for f,c in examples():
            with self.subTest(case=f["name"]):
                r=inspect(c)
                self.assertEqual([r["stage"],r["span"]],f["expect"])

    def test_subsets(self):
        base=load()["base"]
        for bits in itertools.product((False,True), repeat=8):
            n=bits.index(False) if False in bits else 8
            r=inspect(dict(generation=8,vcpu="paper-0",rows=[x for x,k in zip(base,bits) if k]))
            self.assertEqual(r["stage"],base[n-1][0] if n else "unknown")
            self.assertEqual(r["span"],4 if n>=6 else None)

    def test_duration_grid(self):
        base=load()["base"]
        for start,end in itertools.product(range(5,10),range(4,11)):
            rows=[r[:] for r in base]
            rows[4][-1],rows[5][-1]=start,end
            r=inspect(dict(generation=8,vcpu="paper-0",rows=rows))
            self.assertEqual(r["span"],end-start if end>=start else None)

if __name__=="__main__":
    unittest.main()
