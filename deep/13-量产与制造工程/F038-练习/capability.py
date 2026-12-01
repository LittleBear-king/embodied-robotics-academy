"""Synthetic capability arithmetic with explicit evidence gating."""
from dataclasses import dataclass
from fractions import Fraction as F
from math import sqrt
from statistics import stdev
import unittest

BATCHES = {
    "A":(98,99,100,101,102),
    "B":(101,102,103,104,105),
    "C":(96,98,100,102,104),
    "D":(96,97,98,99,100),
    "E":(106,107,108,109,110),
}
LSL,USL = F(94),F(106)

@dataclass(frozen=True)
class Evidence:
    measurement: bool=False
    stable: bool=False
    scoped_groups: bool=False
    distribution: bool=False


def summarize(values):
    z=tuple(map(F,values))
    if len(z)<2:
        raise ValueError("sample variance needs at least two data")
    mean=sum(z)/len(z)
    var=sum((v-mean)**2 for v in z)/(len(z)-1)
    return mean,var


def arithmetic(values,lo=LSL,hi=USL):
    lo,hi=F(lo),F(hi)
    if not lo<hi:
        raise ValueError("two ordered specification limits required")
    mean,var=summarize(values)
    if not var:
        raise ValueError("zero sample variance: no supported finite estimate")
    sd=sqrt(var)
    pu=(hi-mean)/(3*sd)
    pl=(mean-lo)/(3*sd)
    return mean,var,(hi-lo)/(6*sd),min(pu,pl),pu,pl


def qualified(values,evidence):
    missing=tuple(k for k in ("measurement","stable","scoped_groups","distribution")
                  if getattr(evidence,k) is not True)
    if missing:
        return "DIAGNOSTIC_ONLY",missing,None
    return "PREREQUISITES_DECLARED",(),arithmetic(values)


def paired_variance(values):
    n=len(values)
    return F(sum((x-y)**2 for i,x in enumerate(values) for y in values[i+1:]),n*(n-1))


class Tests(unittest.TestCase):
    def test_paper_mean_variance_and_independent_pairs(self):
        for a,m,v in zip(BATCHES.values(),(100,103,100,98,108),
                        (F(5,2),F(5,2),10,F(5,2),F(5,2))):
            self.assertEqual(summarize(a),(m,v))
            self.assertEqual(paired_variance(a),v)
            self.assertAlmostEqual(stdev(a)**2,v)

    def test_separate_center_shift_and_spread(self):
        a,b,c,d,e=(arithmetic(row) for row in BATCHES.values())
        self.assertAlmostEqual(a[2],b[2])
        self.assertAlmostEqual(a[3]/2,b[3])
        self.assertAlmostEqual(a[2]/2,c[2])
        self.assertAlmostEqual(c[2],c[3])
        self.assertLess(d[5],d[4]) # lower side nearer
        self.assertLess(e[4],0)    # signed outside-center diagnostic

    def test_same_n_invalid_for_capability_without_stability(self):
        for row in BATCHES.values():
            tag,why,val=qualified(row,Evidence(True,False,True,True))
            self.assertEqual((tag,why,val),("DIAGNOSTIC_ONLY",("stable",),None))
        self.assertEqual(qualified(BATCHES["A"],Evidence(True,True,True,True))[0],
                         "PREREQUISITES_DECLARED")

    def test_consistent_positive_unit_rescale(self):
        row=BATCHES["B"]
        original=arithmetic(row)
        changed=arithmetic([10*x-200 for x in row],10*LSL-200,10*USL-200)
        for a,b in zip(original[2:],changed[2:]):
            self.assertAlmostEqual(a,b)

    def test_zero_variance_small_sample_and_bad_limits(self):
        for args in (((1,1,1),1,3),((1,),1,3),((1,2),3,2)):
            with self.assertRaises(ValueError):
                arithmetic(*args)


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        for k,row in BATCHES.items():
            m,v,cp,cpk,pu,pl=arithmetic(row)
            print(k,"mean",m,"var",v,"illustrative only Cp/Cpk/Cpu/Cpl",
                  tuple(round(x,6) for x in (cp,cpk,pu,pl)))
        print(qualified(BATCHES["A"],Evidence(True,False,True,True)))
    else:
        unittest.main()
