import unittest
from itertools import product
from model import fixture,review

class TestPaths(unittest.TestCase):
    def test_fixed(self):
        f=fixture(); modes=f.pop("modes")
        self.assertEqual(review(**f,paths=modes["root-only"]),("missing",[("book","shape",("shelf","shape")),("shape","clock",None)]))
        self.assertEqual(review(**f,paths=modes["per-owner"]),("candidates",[("book","shape",("shelf","shape")),("shape","clock",("shelf","clock"))]))
        self.assertEqual(review("a",{"a":["b"],"b":["a"]},{"d":{"a":"a","b":"b"}},{"a":["d"],"b":["d"]})[0],"candidates")
        with self.assertRaises(ValueError):
            review(**f,paths={"shape":["missing"]})
        with self.assertRaises(ValueError):
            review(**f,paths={"shape":["/real"]})

    def test_reference(self):
        seqs=[[],["d"],["e"],["d","e"],["e","d"]]
        for a,b,p,q in product(seqs,seqs,range(4),range(4)):
            s={"d":{},"e":{}}
            for i,k in enumerate(("d","e")):
                if p&(1<<i): s[k]["mid"]="mid"
                if q&(1<<i): s[k]["leaf"]="leaf"
            found_mid=next((k for k in a if (p&1 if k=="d" else p&2)),None)
            found_leaf=next((k for k in b if (q&1 if k=="d" else q&2)),None)
            want=[("top","mid",(found_mid,"mid") if found_mid else None)]
            if found_mid:
                want.append(("mid","leaf",(found_leaf,"leaf") if found_leaf else None))
            self.assertEqual(review("top",{"top":["mid"],"mid":["leaf"],"leaf":[]},s,{"top":a,"mid":b}),
                             ("candidates" if found_mid and found_leaf else "missing",want))
