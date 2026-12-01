"""Fictional parallelogram closed-loop residual; no assembly or hardware."""
import math
import sys
import unittest

def edges(a,b,g): # absolute left arm, right arm, bridge angles
    left=(2*math.cos(a)+4*math.cos(g), 2*math.sin(a)+4*math.sin(g))
    right=(4+2*math.cos(b),2*math.sin(b))
    return left,right

def residual(a,b,g):
    p,q=edges(a,b,g)
    return tuple(u-v for u,v in zip(p,q))

def jacobian(a,b,g):
    return ((-2*math.sin(a),2*math.sin(b),-4*math.sin(g)),
            (2*math.cos(a),-2*math.cos(b),4*math.cos(g)))

def rank(j,tol=1e-10):
    u,v=j
    if any(abs(u[i]*v[k]-u[k]*v[i])>tol for i,k in ((0,1),(0,2),(1,2))): return 2
    return int(any(abs(x)>tol for row in j for x in row))

A=math.atan2(4,3)
class Test(unittest.TestCase):
    def test_known_point_witness(self):
        p,q=edges(A,A,0)
        for a,b in zip(p+q,(5.2,1.6,5.2,1.6)): self.assertAlmostEqual(a,b)
    def test_three_tree_coordinates_not_three_independent_controls(self):
        j=jacobian(A,A,0)
        self.assertEqual(rank(j),2)
        self.assertEqual(tuple(row[0]+row[1] for row in j),(0.0,0.0))
    def test_rank_at_flat_pose_is_not_regular(self):
        self.assertEqual(rank(jacobian(0,0,0)),1)
        self.assertEqual(rank(jacobian(0.01,0.01,0)),2)
    def test_open_tree_permits_incompatible_pose(self):
        self.assertGreater(math.hypot(*residual(A,A+0.1,0)),0.19)
    def test_independent_finite_difference(self):
        p=(A,A,0)
        h=1e-5
        expected=jacobian(*p)
        for i in range(3):
            u=list(p); v=list(p); u[i]+=h; v[i]-=h
            for k,(x,y) in enumerate(zip(residual(*u),residual(*v))):
                self.assertAlmostEqual((x-y)/(2*h),expected[k][i],places=8)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        print("regular:",edges(A,A,0),rank(jacobian(A,A,0)))
        print("straight:",residual(0,0,0),rank(jacobian(0,0,0)))
        print("open mismatch:",residual(A,A+0.1,0))
        print("Fictional only; no production usability or dynamic proof.")
    else: sys.exit("use --test or no argument")
