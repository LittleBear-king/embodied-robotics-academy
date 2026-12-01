"""Small synthetic one-contact inverse dynamics QP and independent equality KKT."""
from math import isfinite
import sys
import unittest

EQ=((3.,1.,0.,-1.),(1.,1.,-1.,-1.),(1.,1.,0.,0.))
BEQ=(-30.,-10.,0.)
WEIGHT=.125


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def projections(z,umax):
    r=tuple(dot(row,z)-b for row,b in zip(EQ,BEQ))
    return r,max(0.,abs(z[2])-umax,-z[3])


def solve(a,b):
    m=[list(row)+[r] for row,r in zip(a,b)]
    n=len(b)
    for k in range(n):
        pivot=max(range(k,n),key=lambda i:abs(m[i][k]))
        if abs(m[pivot][k])<1e-11:
            raise ValueError("singular KKT")
        m[k],m[pivot]=m[pivot],m[k]
        z=m[k][k]
        m[k]=[v/z for v in m[k]]
        for j in range(n):
            if j!=k:
                h=m[j][k]
                m[j]=[u-h*v for u,v in zip(m[j],m[k])]
    return tuple(row[-1] for row in m)


def optimum(target,umax):
    if not all(isfinite(x) for x in (target,umax)) or umax<0:
        raise ValueError("finite target and valid torque bound")
    low=max(-15.,(-umax-20.)/2)
    high=(umax-20.)/2
    if low>high:
        raise ValueError("no feasible actuator interval")
    base=max(low,min(high,target/(1+4*WEIGHT)))
    return (base,-base,-20-2*base,30+2*base)


def kkt(target,active_lower_torque=None):
    e=EQ if active_lower_torque is None else EQ+((0.,0.,1.,0.),)
    rhs=BEQ if active_lower_torque is None else BEQ+(active_lower_torque,)
    h=(2.,0.,2*WEIGHT,0.)
    top=tuple(tuple(d if j==i else 0. for j in range(4))
              +tuple(row[i] for row in e) for i,d in enumerate(h))
    bottom=tuple(row+(0.,)*len(e) for row in e)
    return solve(top+bottom,(2*target,0.,-40*WEIGHT,0.)+rhs)


class Evidence(unittest.TestCase):
    def close_tuple(self,a,b):
        for x,y in zip(a,b):
            self.assertAlmostEqual(x,y,places=9)

    def test_independent_kkt_and_manual_active_solution(self):
        z=optimum(3.,22.)
        self.assertEqual(z,(1.,-1.,-22.,32.))
        self.close_tuple(kkt(3.,-22.)[:4],z)
        self.assertAlmostEqual(kkt(3.,-22.)[-1],-1.5)
        r,v=projections(z,22.)
        self.close_tuple(r,(0.,0.,0.))
        self.assertEqual(v,0.)

    def test_unconstrained_kkt_and_missed_torque_limit(self):
        free=kkt(3.)[:4]
        self.close_tuple(free,(2.,-2.,-24.,34.))
        self.assertAlmostEqual(projections(free,22.)[1],2.)
        chosen=optimum(.6,22.)
        self.close_tuple(chosen,(.4,-.4,-20.8,30.8))
        self.close_tuple(kkt(.6)[:4],chosen)

    def test_wrong_no_floating_row_hidden_root_residual(self):
        r,v=projections((1.,-1.,-20.,30.),22.)
        self.assertEqual(r,(2.,0.,0.))
        self.assertEqual(v,0.)

    def test_independent_cartesian_free_body_oracle(self):
        a,r,u,n=optimum(3.,22.)
        self.assertAlmostEqual(2*a,-u-20.)
        self.assertAlmostEqual(a+r,u+n-10.)
        self.assertAlmostEqual(3*a+r,n-30.)

    def test_feasible_negative_capacity_and_unilateral_rejection(self):
        z=optimum(-100.,22.)
        self.assertEqual(z,(-15.,15.,10.,0.))
        self.assertEqual(projections(z,22.),((0.,0.,0.),0.))
        r,v=projections((-16.,16.,12.,-2.),22.)
        self.assertEqual(r,(0.,0.,0.))
        self.assertEqual(v,2.)
        with self.assertRaises(ValueError):
            optimum(3.,-1.)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        z=optimum(3.,22.)
        print("a_base, a_joint, torque, reaction",z,"residuals",projections(z,22.))
        print("ignored root row",projections((1.,-1.,-20.,30.),22.))
    else:
        unittest.main()
