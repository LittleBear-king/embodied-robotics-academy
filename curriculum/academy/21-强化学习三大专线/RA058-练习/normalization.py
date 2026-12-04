"""Rational offline checks for normalization, not a policy implementation."""
from fractions import Fraction as F
from itertools import product
import json
import sys
import unittest


def moments(rows):
    xs=[F(x) for x,valid in rows if valid]
    if not xs:
        raise ValueError("no valid samples")
    mu=sum(xs)/len(xs)
    return len(xs),mu,sum((x-mu)**2 for x in xs)/len(xs)


def welford(rows):
    n=0
    mu=ssd=F(0)
    for x,valid in rows:
        if not valid:
            continue
        n+=1
        delta=x-mu
        mu+=delta/n
        ssd+=delta*(x-mu)
    if n==0:
        raise ValueError("no valid samples")
    return n,mu,ssd/n


def sign_norm_pair(a,b):
    # Population standardization of two unequal observations at epsilon zero.
    # Equal observations use the explicitly documented zero-content convention.
    s=(a>b)-(a<b)
    return s,-s


def pair_expected(p,qa,qb):
    score=lambda a:a-p
    values=(qa,qb)
    total=F(0)
    for a,b in product((0,1),repeat=2):
        prob=(p if a else 1-p)*(p if b else 1-p)
        za,zb=sign_norm_pair(values[a],values[b])
        total+=prob*(score(a)*za+score(b)*zb)/2
    return total


def raw(p,q0,q1):
    return p*(1-p)*(q1-q0)


def diff(p,q0,q1):
    h=F(1,17)
    def obj(x):
        return (1-x)*q0+x*q1
    return p*(1-p)*(obj(p+h)-obj(p-h))/(2*h)


def report():
    p=F(1,4)
    a=F(1,4)*raw(F(1,2),0,8)+F(3,4)*raw(F(1,2),2,0)
    # Exact conditioning on a fixed, perfectly known local moment table.
    local=F(1,4)*raw(F(1,2),0,2)+F(3,4)*raw(F(1,2),2,0)
    clean=((1,True),(3,True),(99,False))
    return dict(raw=str(raw(p,1,5)), centered_two=str(raw(p,1,5)/2),
                self_z=str(pair_expected(p,1,5)), raw_groups=str(a), local_groups=str(local),
                masked=list(map(str,moments(clean))), padding_bug=list(map(str,moments(((1,True),(3,True),(99,True))))),
                pair_cases=3*3*3, mask_cases=3**3*(2**3-1))


class Test(unittest.TestCase):
    def test_pairs(self):
        for p,a,b in product((F(1,4),F(1,2),F(3,4)),(-2,0,1),(-3,0,2)):
            sign=(b>a)-(b<a)
            self.assertEqual(raw(p,a,b),diff(p,a,b))
            self.assertEqual(pair_expected(p,a,b),p*(1-p)*sign)

    def test_masked_reference(self):
        for xs in product((-2,0,3),repeat=3):
            for mask in product((False,True),repeat=3):
                if any(mask):
                    rows=tuple(zip(xs,mask))
                    self.assertEqual(moments(rows),welford(rows))

    def test_report(self):
        self.assertEqual(report()["raw"],"3/4")
        self.assertEqual(report()["centered_two"],"3/8")
        self.assertEqual(report()["self_z"],"3/16")
        self.assertEqual(report()["raw_groups"],"1/8")
        self.assertEqual(report()["local_groups"],"-1/4")

    def test_order(self):
        self.assertEqual(sign_norm_pair(1,5),(-1,1))
        self.assertEqual(sign_norm_pair(F(3),F(3)),(0,0))
        self.assertEqual(sign_norm_pair(11,51),(-1,1))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            moments(((3,False),))
        self.assertEqual(moments(((3,True),)),(1,3,0))

    def test_padding(self):
        self.assertEqual(report()["masked"],["2","2","1"])
        self.assertEqual(report()["padding_bug"],["3","103/3","18824/9"])


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
