import unittest
from itertools import product
from model import load, review, FIELDS

D=load()
C,B=D["contract"],D["observed"]

class Tests(unittest.TestCase):
    def test_fixed(self):
        self.assertEqual(review(C,B),("paper_match",()))
        for change,field in zip(D["variants"].values(),("image","config","effective","epoch")):
            self.assertEqual(review(C,dict(B,**change)),("blocked",("mismatch:"+field,)))
        self.assertEqual(review(C,dict(B,config=None,effective="wrong")),
                         ("blocked",("missing:config","mismatch:effective")))
        for bad in (dict(B,image=False),dict(B,config="")):
            with self.assertRaises(ValueError):
                review(C,bad)
        with self.assertRaises(ValueError):
            review(dict(C,image=""),B)
    def test_cartesian(self):
        for flags in product(("right","wrong","missing"),repeat=len(FIELDS)):
            o={f:(C[f] if flag=="right" else "other") for f,flag in zip(FIELDS,flags) if flag!="missing"}
            expected=tuple(("missing:" if flag=="missing" else "mismatch:")+f
                           for f,flag in zip(FIELDS,flags) if flag!="right")
            result=("blocked",expected) if expected else ("paper_match",())
            self.assertEqual(review(C,o),result)
            self.assertEqual(review(C,dict(reversed(list(o.items())))),result)

if __name__=="__main__":
    unittest.main()
