"""Enumerate all 2-contact modes, naming unsupported singular systems separately."""
from itertools import product
from math import isfinite
import sys
import unittest


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def residual(lam,w):
    return (max(0., *(-x for x in lam)),
            max(0., *(-x for x in w)),
            max(abs(x*y) for x,y in zip(lam,w)))


def modes(a,q,tol=1e-10):
    if not all(isfinite(x) for x in (*q,*a[0],*a[1])) or not isfinite(tol) or tol<=0:
        raise ValueError("finite data and positive tolerance")
    for mask in product((False,True),repeat=2):
        idx=[i for i,use in enumerate(mask) if use]
        lam=[0.,0.]
        if len(idx)==1:
            i=idx[0]
            if abs(a[i][i])<tol:
                yield mask,None,None,None,"singular"
                continue
            lam[i]=-q[i]/a[i][i]
        elif len(idx)==2:
            (p,r),(s,t)=a
            det=p*t-r*s
            if abs(det)<tol:
                yield mask,None,None,None,"singular"
                continue
            lam=[(-t*q[0]+r*q[1])/det,(s*q[0]-p*q[1])/det]
        lam=tuple(lam)
        w=tuple(dot(row,lam)+c for row,c in zip(a,q))
        err=residual(lam,w)
        yield mask,lam,w,err,"valid" if max(err)<=tol else "invalid"


G=((2.,-1.),(-1.,2.))


class Evidence(unittest.TestCase):
    def valid(self,a,q):
        return [x for x in modes(a,q) if x[-1]=="valid"]

    def test_both_active_unique_coupling_exact(self):
        resulting=list(modes(G,(-1.,.3)))
        self.assertEqual(len(resulting),4)
        good=self.valid(G,(-1.,.3))
        self.assertEqual([x[0] for x in good],[(True,True)])
        lam,w=good[0][1:3]
        self.assertAlmostEqual(lam[0],17/30)
        self.assertAlmostEqual(lam[1],2/15)
        self.assertAlmostEqual(max(map(abs,w)),0.)
        first=next(x for x in resulting if x[0]==(True,False))
        self.assertAlmostEqual(first[2][1],-.2)
        self.assertAlmostEqual(first[3][1],.2)

    def test_singleton_and_empty_cases(self):
        one=self.valid(G,(-1.,.7))
        self.assertEqual([x[0] for x in one],[(True,False)])
        self.assertEqual(one[0][1],(.5,0.))
        self.assertAlmostEqual(one[0][2][1],.2)
        self.assertEqual([x[0] for x in self.valid(G,(.2,.4))],[(False,False)])

    def test_biactive_zero_same_solution_multiple_labels(self):
        good=self.valid(G,(-1.,.5))
        self.assertEqual([x[0] for x in good],[(True,False),(True,True)])
        for _,lam,w,err,_ in good:
            self.assertEqual(lam,(.5,0.))
            self.assertEqual(w,(0.,0.))
            self.assertEqual(err,(0.,0.,0.))

    def test_singular_distinct_force_splits_and_continuum_witness(self):
        a=((1.,1.),(1.,1.))
        data=list(modes(a,(-1.,-1.)))
        self.assertEqual(data[-1][-1],"singular")
        self.assertEqual([x[1] for x in data if x[-1]=="valid"],[(0.,1.),(1.,0.)])
        for lam in ((.2,.8),(.3,.7)):
            w=tuple(dot(row,lam)-1. for row in a)
            self.assertEqual(residual(lam,w),(0.,0.,0.))

    def test_nonnegative_not_sufficient_and_no_solution_case(self):
        self.assertEqual(residual((1.,.5),(.2,0.)),(0.,0.,.2))
        self.assertFalse(self.valid(((0.,0.),(0.,0.)),(-1.,.1)))
        with self.assertRaises(ValueError):
            list(modes(G,(float("nan"),.3)))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for x in modes(G,(-1.,.3)):
            print(x)
    else:
        unittest.main()
