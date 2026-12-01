"""Discrete ideal hazards as exact fractions, no real lifetime or machine claim."""
from fractions import Fraction as Q
from math import prod
import sys
import unittest


CONST=(Q(1,10),)*5
RISING=(Q(1,50),Q(3,50),Q(1,10),Q(7,50),Q(9,50))
SAME_END_A=(Q(1,10),Q(1,10))
SAME_END_B=(Q(1,20),Q(14,95))


def history(hazards):
    if not hazards or any(not isinstance(h,Q) or not 0<=h<=1 for h in hazards):
        raise ValueError("need proper rational toy probabilities")
    survivor=Q(1)
    out=[]
    for h in hazards:
        failures=survivor*h
        survivor-=failures
        out.append((h,failures,survivor,1-survivor))
    return tuple(out)


class Checks(unittest.TestCase):
    def test_constant_and_nonconstant(self):
        a,b=history(CONST),history(RISING)
        self.assertEqual(a[-1][2],Q(59049,100000))
        self.assertEqual(sum(CONST),sum(RISING))
        self.assertNotEqual(a[-1][2],b[-1][2])
        self.assertEqual([x[0] for x in a],[Q(1,10)]*5)
        self.assertGreater(a[0][1],a[3][1])

    def test_equal_endpoint_different_history(self):
        a,b=history(SAME_END_A),history(SAME_END_B)
        self.assertEqual(a[-1][2],b[-1][2])
        self.assertEqual(a[-1][2],Q(81,100))
        self.assertNotEqual(a[0],b[0])

    def test_oracle_product(self):
        for hs in (CONST,RISING,SAME_END_B,(Q(1),Q(0))):
            result=history(hs)
            for i,(_,p,s,c) in enumerate(result):
                self.assertEqual(s,prod((1-h for h in hs[:i+1]),start=Q(1)))
                self.assertEqual(sum(x[1] for x in result[:i+1]),c)
                if i:
                    self.assertEqual(result[i-1][2]*hs[i],p)

    def test_long_window_and_conditional_survival(self):
        a,b=history(CONST),history(RISING)
        self.assertEqual(a[1][3],Q(19,100))
        self.assertNotEqual(a[1][3],sum(CONST[:2]))
        self.assertEqual(a[4][2]/a[2][2],a[1][2])
        self.assertEqual(b[4][2]/b[2][2],Q(86,100)*Q(82,100))
        self.assertLess(b[4][2]/b[2][2],b[1][2])

    def test_constant_strata_change_mix(self):
        high,low=history((Q(1,2),)*2),history((Q(0),)*2)
        self.assertEqual((high[0][1]+low[0][1])/2,Q(1,4))
        self.assertEqual((high[1][1]+low[1][1])/(high[0][2]+low[0][2]),Q(1,6))

    def test_domain_and_terminal(self):
        for bad in ((),(Q(-1,2),),(Q(5,4),),(0.1,)):
            with self.assertRaises(ValueError): history(bad)


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for k,arr in (("constant",CONST),("rising",RISING),
                      ("same endpoint A",SAME_END_A),("same endpoint B",SAME_END_B)):
            print(k,history(arr))
        print("teaching model only")
    else:
        sys.exit("use --test or no argument")
