"""Fictional rigid-link tensor checks; no physical asset, material or hardware."""
from fractions import Fraction as Q
import sys
import unittest

M=12
L=(6,4,2) # Full lengths in a consistent toy unit.
R=((Q(3,5),Q(-4,5),0),(Q(4,5),Q(3,5),0),(0,0,1))
D=(1,2,0) # COM from candidate origin, expressed in candidate frame.

def T(a): return tuple(zip(*a))

def mul(a,b):
    return tuple(tuple(sum(x*y for x,y in zip(v,w)) for w in T(b)) for v in a)

def block(m,lengths):
    if m<=0 or len(lengths)!=3 or any(x<=0 for x in lengths):
        raise ValueError("positive mass and full toy lengths")
    diag=tuple(Q(m,12)*sum(lengths[j]**2 for j in range(3) if j!=i) for i in range(3))
    return tuple(tuple(diag[i] if i==j else 0 for j in range(3)) for i in range(3))

def rotate(tensor, r): return mul(mul(r,tensor),T(r))

def transport(tensor,m,d):
    s=sum(x*x for x in d)
    return tuple(tuple(tensor[i][j]+m*((s if i==j else 0)-d[i]*d[j])
                 for j in range(3)) for i in range(3))

def calc():
    com=rotate(block(M,L),R)
    return com,transport(com,M,D)

class Tests(unittest.TestCase):
    def test_center_principal_witness(self):
        self.assertEqual(tuple(block(M,L)[i][i] for i in range(3)),(20,40,52))
    def test_rotation_trace_and_off_diagonal(self):
        com,_=calc()
        self.assertEqual((com[0][0],com[0][1],com[1][1],com[2][2]),(Q(164,5),Q(-48,5),Q(136,5),52))
        self.assertEqual(sum(com[i][i] for i in range(3)),112)
    def test_independent_orthogonal_two_axis_moment(self):
        # Candidate first principal axis is represented by R's first column.
        v=tuple(x[0] for x in R)
        com,_=calc()
        self.assertEqual(sum(v[i]*com[i][j]*v[j] for i in range(3) for j in range(3)),20)
    def test_origin_shift_via_independent_point_mass_witness(self):
        com,shift=calc()
        self.assertEqual(shift[2][2]-com[2][2],12*5)
        self.assertEqual(shift[0][1]-com[0][1],-24)
        for idx,v in enumerate(((1,0,0),(0,1,0),(0,0,1),(1,1,0))):
            diff=sum(v[i]*(shift[i][j]-com[i][j])*v[j] for i in range(3) for j in range(3))
            cross=(D[1]*v[2]-D[2]*v[1],D[2]*v[0]-D[0]*v[2],D[0]*v[1]-D[1]*v[0])
            self.assertEqual(diff,M*sum(x*x for x in cross),idx)
    def test_bad_lengths_are_refused(self):
        with self.assertRaises(ValueError): block(M,(6,4,0))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for label,mat in zip(("at COM","at comparison origin"),calc()):
            print(label,[[str(x) for x in row] for row in mat])
        print("Synthetic nominal tensor only; no actual mass, fill, or validation.")
    else: sys.exit("use --test or no argument")
