import unittest
from itertools import product
from lab import *
class FirstDivergence(unittest.TestCase):
    def test_baseline(self):
        self.assertIsNone(first_diff(oracle(STREAM),implementation(STREAM)))
    def test_mutants(self):
        for k,w,f in [("mask",0,"keys"),("duplicate",1,"keys"),
                      ("denominator",0,"gradient"),("empty-step",2,"gradient")]:
            d=first_diff(oracle(STREAM),implementation(STREAM,k))
            self.assertEqual((d["window"],d["field"]),(w,f))
    def test_hard_equality_invalid_count(self):
        s=((("a",1,0,True),("a",1,0,True)),)
        a,b=oracle(s),implementation(s,"duplicate")
        self.assertEqual(a[0][4],b[0][4]); self.assertEqual(first_diff(a,b)["field"],"keys")
    def test_coverage_auxiliary(self):
        self.assertEqual(first_diff(oracle(STREAM),[])["field"],"trace_length")
    def test_conflict(self):
        with self.assertRaises(ValueError):
            oracle(((("a",1,0,True),("a",1,1,True)),))
    def test_enumerated_flags(self):
        for x in product((False,True),repeat=4):
            s=(tuple((str(i%2),i%2,3+i%2,x[i]) for i in range(4)),)
            self.assertIsNone(first_diff(oracle(s),implementation(s)))
if __name__=="__main__": unittest.main()
