"""Exact-rational 1D factor graph lesson. No sensors or devices."""
from fractions import Fraction as F
import sys
import unittest

# (factor type, source, target, measured target minus source)
EDGES=(("odometry","A","B",2),("landmark","A","L",5),("landmark","B","L",2))
NODES=("A","B","L")


def residuals(pos):
    return tuple(pos[t]-pos[s]-d for _,s,t,d in EDGES)


def energy(pos):
    return sum(r*r for r in residuals(pos))


def normal():
    jac=[[int(n==t)-int(n==s) for n in NODES] for _,s,t,_ in EDGES]
    h=tuple(tuple(sum(row[i]*row[j] for row in jac) for j in range(3)) for i in range(3))
    c=tuple(sum(row[i]*e[-1] for row,e in zip(jac,EDGES,strict=True)) for i in range(3))
    return h,c


def solve(anchor):
    if anchor is None:  # refuse arbitrary numeric pose
        return None,"gauge_free"
    h,c=normal()
    a=F(anchor)
    q,r=(F(c[j])-h[j][0]*a for j in (1,2))
    aa,ab=h[1][1:]
    ba,bb=h[2][1:]
    det=aa*bb-ab*ba
    if det==0:
        return None,"still_singular"
    return dict(zip(NODES,(a,(bb*q-ab*r)/det,(aa*r-ba*q)/det),strict=True)),"anchored"


class Test(unittest.TestCase):
    def test_exact_anchored_compromise(self):
        p,state=solve(0)
        self.assertEqual((state,p),("anchored",{"A":0,"B":F(7,3),"L":F(14,3)}))
        self.assertEqual(residuals(p),(F(1,3),-F(1,3),F(1,3)))
        self.assertEqual(energy(p),F(1,3))

    def test_manual_shift_keeps_edges(self):
        p,_=solve(0)
        q,_=solve(11)
        self.assertEqual(q,{n:x+11 for n,x in p.items()})
        self.assertEqual(residuals(q),residuals(p))

    def test_null_direction_and_rank_witness(self):
        h,_=normal()
        self.assertEqual(tuple(sum(r) for r in h),(0,0,0))
        self.assertEqual(h[1][1]*h[2][2]-h[1][2]*h[2][1],3)
        self.assertEqual(solve(None),(None,"gauge_free"))

    def test_hard_anchor_does_not_erase_inconsistent_loop(self):
        self.assertEqual(residuals({"A":0,"B":2,"L":5}),(0,0,1))
        self.assertEqual(sum((2,2,-5)),-1)
        self.assertLess(energy(solve(0)[0]),1)


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        print("normal",normal())
        for anchor in (None,0,11):
            p,status=solve(anchor)
            print(anchor,status,p,None if p is None else residuals(p))
    else:
        raise SystemExit("usage: gauge_graph.py [--test]")
