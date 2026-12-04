"""Synthetic finite and affine action probability checks; no environment."""
from fractions import Fraction as F
from itertools import product
import json
import math
import sys
import unittest


def categorical(masses, legal):
    if not legal or any(masses[i] <= 0 for i in legal):
        raise ValueError("no complete positive legal support")
    total = sum(masses[i] for i in legal)
    return tuple(F(m,total) if i in legal else F(0) for i,m in enumerate(masses))


def logmass(mass):
    return -math.inf if mass == 0 else math.log(mass)


def stable_log(logits, legal, i):
    if not legal:
        raise ValueError("empty legal set")
    if i not in legal:
        return -math.inf
    top=max(logits[k] for k in legal)
    return logits[i]-top-math.log(sum(math.exp(logits[k]-top) for k in legal))


def joint(p,r0,r1):
    return ((1-p)*(1-r0),(1-p)*r0,p*(1-r1),p*r1)


def enumerate_tickets(pn,pd,r0n,r1n,rd):
    counts=[0]*4
    for a,b in product(range(pd),range(rd)):
        first=int(a<pn)
        second=int(b<(r1n if first else r0n))
        counts[2*first+second]+=1
    return tuple(F(k,pd*rd) for k in counts)


def uniform_interval(left,right):
    return max(F(0),min(F(1),right)-max(F(-1),left))/2


def affine_interval(a,b,lo,hi):
    x,y=sorted(((lo-b)/a,(hi-b)/a))
    return uniform_interval(x,y)


def clamped(lo,hi):
    return F(lo+1,2), F(hi-lo,2), F(1-hi,2)


def report():
    probs=categorical((1,3,99),(0,1))
    p=F(1,4)
    j=joint(p,F(1,2),F(3,4))
    independent=p*(j[1]+j[3])
    return dict(legal=list(map(str,probs)),joint11=str(j[3]),wrong_marginal=str(independent),
                ratio=str(j[3]/independent),affine_density="1/4",
                clamp=list(map(str,clamped(F(-1,2),F(1,2)))), grid=3**3+3**3)


class Test(unittest.TestCase):
    def test_joint(self):
        for pn,r0,r1 in product(range(1,4),repeat=3):
            self.assertEqual(joint(F(pn,4),F(r0,4),F(r1,4)),
                             enumerate_tickets(pn,4,r0,r1,4))
        self.assertAlmostEqual(logmass(F(1,4))+logmass(F(3,4)),logmass(F(3,16)))

    def test_shift_and_mask(self):
        masses=(1,3,99)
        for shift in (-1000,0,1000):
            logits=tuple(math.log(m)+shift for m in masses)
            for i,p in enumerate(categorical(masses,(0,1))):
                self.assertAlmostEqual(stable_log(logits,(0,1),i),logmass(p),places=10)
        with self.assertRaises(ValueError):
            stable_log((0,0),(),0)

    def test_affine_cell(self):
        for a,b,k in product((-2,1,2),(-1,0,3),range(3)):
            alo,ahi=sorted((F(b-a),F(b+a)))
            u=alo+(ahi-alo)*F(k,3)
            v=u+(ahi-alo)/3
            by_density=(v-u)/(2*abs(a))
            self.assertEqual(affine_interval(F(a),F(b),u,v),by_density)

    def test_clamp(self):
        lo,hi=F(-1,2),F(1,2)
        a,m,b=clamped(lo,hi)
        self.assertEqual((a,m,b),(F(1,4),F(1,2),F(1,4)))
        self.assertEqual(a,uniform_interval(F(-1),lo))
        self.assertEqual(m,uniform_interval(lo,hi))
        self.assertEqual(b,uniform_interval(hi,F(1)))

    def test_ratio(self):
        self.assertEqual(report()["joint11"],"3/16")
        self.assertEqual(report()["wrong_marginal"],"9/64")
        self.assertEqual(report()["ratio"],"4/3")

    def test_invalid_support(self):
        self.assertEqual(logmass(categorical((1,3,99),(0,1))[2]),-math.inf)
        with self.assertRaises(ValueError):
            categorical((1,3,99),())


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
