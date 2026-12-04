from itertools import product
import unittest
from model import compare,examples,map_id


class Cases(unittest.TestCase):
    def test_fixed(self):
        for c,f in examples():
            with self.subTest(case=c["name"]):
                r=compare(f)
                self.assertEqual([r[k] for k in ("identity","owner","data")],c["expect"])

    def test_dense_range(self):
        for start,limit,canonical in product(range(4),range(1,5),range(4)):
            table=dict(zip(range(start,start+limit),range(canonical,canonical+limit)))
            for n in range(10):
                self.assertEqual(map_id(n,[[start,canonical,limit]]),
                                 ("ok",table[n]) if n in table else ("unmapped",None))

    def test_ambiguous_not_ordered(self):
        a=[[0,100,5],[2,502,2]]
        self.assertEqual(map_id(2,a),("ambiguous",None))
        self.assertEqual(map_id(2,a[::-1]),("ambiguous",None))


if __name__=="__main__":
    unittest.main()
