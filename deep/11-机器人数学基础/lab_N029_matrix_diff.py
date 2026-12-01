"""Synthetic matrix least-squares checks in exact rational arithmetic."""
from fractions import Fraction as Q
import unittest


A = ((1,2,0),(0,-1,3))
X = ((2,7),(4,11),(5,13))
C = ((7,30),(13,25))
D = ((2,1),(-1,0),(0,3))
G = ((3,-1),(8,-5),(-6,9))


def trans(x):
    return tuple(zip(*x))


def mm(a,b):
    if len(a[0])!=len(b):
        raise ValueError("shape mismatch")
    return tuple(tuple(sum(x*y for x,y in zip(row,col)) for col in trans(b))
                 for row in a)


def plus(a,b,scale=1):
    if len(a)!=len(b) or tuple(map(len,a))!=tuple(map(len,b)):
        raise ValueError("shape mismatch")
    return tuple(tuple(x+scale*y for x,y in zip(ra,rb)) for ra,rb in zip(a,b))


def inner(a,b):
    if len(a)!=len(b) or tuple(map(len,a))!=tuple(map(len,b)):
        raise ValueError("shape mismatch")
    return sum(x*y for ra,rb in zip(a,b) for x,y in zip(ra,rb))


def loss(x,c=C):
    r=plus(mm(A,x),c,-1)
    return Q(inner(r,r),2)


def grad(x,c=C):
    return mm(trans(A),plus(mm(A,x),c,-1))


def cd(x,d,h,fn=loss):
    return (fn(plus(x,d,h))-fn(plus(x,d,-h)))/(2*h)


def basis(i,j):
    return tuple(tuple(int((a,b)==(i,j)) for b in range(2)) for a in range(3))


class Lab(unittest.TestCase):
    def test_manual_residual_loss_gradient(self):
        self.assertEqual(plus(mm(A,X),C,-1),((3,-1),(-2,3)))
        self.assertEqual(loss(X),Q(23,2))
        self.assertEqual(grad(X),G)

    def test_components_via_independent_loss(self):
        for i in range(3):
            for j in range(2):
                self.assertEqual(cd(X,basis(i,j),Q(1,16)),G[i][j])

    def test_direction_and_forward_curvature(self):
        self.assertEqual(mm(A,D),((0,1),(1,9)))
        for h in (Q(1,10),Q(1,100)):
            self.assertEqual(cd(X,D,h),24)
            fwd=(loss(plus(X,D,h))-loss(X))/h
            self.assertEqual(fwd,Q(24)+Q(83,2)*h)
        self.assertEqual(inner(G,D),24)

    def test_transpose_and_factor_defects_are_detectable(self):
        r=plus(mm(A,X),C,-1)
        probe=basis(0,1)
        self.assertNotEqual(inner(mm(trans(A),trans(r)),probe),cd(X,probe,Q(1,10)))
        self.assertNotEqual(2*inner(G,D),cd(X,D,Q(1,10)))
        with self.assertRaises(ValueError):
            mm(A,r)

    def test_structural_null_direction_and_zero_gradient_nonunique(self):
        z=((-6,-12),(3,6),(1,2))
        self.assertEqual(mm(A,z),((0,0),(0,0)))
        self.assertEqual(cd(X,z,Q(1,2)),0)
        self.assertEqual(loss(plus(X,z)),loss(X))
        self.assertEqual(grad(plus(X,z)),G)
        target=mm(A,X)
        for x in (X,plus(X,z)):
            self.assertEqual(loss(x,target),0)
            self.assertEqual(grad(x,target),((0,0),(0,0),(0,0)))

    def test_units_common_scale_with_weight(self):
        h=Q(1,7)
        q=100
        # Same physical residual in cm, weight 1/q**2.
        ccm=tuple(tuple(q*v for v in row) for row in C)
        xcm=tuple(tuple(q*v for v in row) for row in X)
        dcm=tuple(tuple(q*v for v in row) for row in D)
        metric=lambda x: loss(x,ccm)/(q*q)
        gcm=tuple(tuple(Q(v,q*q) for v in row) for row in grad(xcm,ccm))
        self.assertEqual(gcm,tuple(tuple(Q(v,q) for v in row) for row in G))
        self.assertEqual(metric(xcm),loss(X))
        self.assertEqual(cd(xcm,dcm,h,metric),inner(gcm,dcm))


if __name__=="__main__":
    print("loss",loss(X),"G",grad(X),"AD",mm(A,D),
          "directional",cd(X,D,Q(1,10)),flush=True)
    unittest.main(verbosity=2)
