"""Synthetic unactuated-base balance and independent two-particle momentum oracle."""
import sys
import unittest

M0, M1, M2 = 3., 1., 2.


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def scale(s,a):
    return tuple(s*x for x in a)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def residual(a,u,external=0.):
    base,r,s=a
    a0=(M0+M1+M2)*base + M1*r + M2*s - external
    a1=M1*(base+r)-u[0]
    a2=M2*(base+s)-u[1]-external
    return a0,a1,a2


def newton_cartesian(u,external=0.):
    a0=-(u[0]+u[1])/M0
    a1=u[0]/M1
    a2=(u[1]+external)/M2
    return a0,a1-a0,a2-a0


def momentum_1d(v):
    base,r,s=v
    return M0*base+M1*(base+r)+M2*(base+s)


def momentum_pair(points, velocities, masses):
    momenta=tuple(scale(m,v) for m,v in zip(masses,velocities))
    return add(*momenta),sum(cross(p,mv) for p,mv in zip(points,momenta))


def step_pair(points, velocities, masses, step, external):
    separation=add(points[1],scale(-1,points[0]))
    f0=scale(3,separation)
    internal=(f0,scale(-1,f0))
    next_v=tuple(add(v,scale(step/m,add(fi,fe)))
                 for v,m,fi,fe in zip(velocities,masses,internal,external))
    next_p=tuple(add(p,scale(step,v)) for p,v in zip(points,next_v))
    return next_p,next_v


class Evidence(unittest.TestCase):
    def close_tuple(self, a,b):
        for x,y in zip(a,b):
            self.assertAlmostEqual(x,y,places=10)

    def test_unactuated_base_rejects_prescribed_acceleration(self):
        a=(0.,2.,-1.)
        self.close_tuple(residual(a,(2.,-2.)),(0.,0.,0.))
        bad=(0.,2.,1.)
        self.close_tuple(residual(bad,(2.,2.)),(4.,0.,0.))

    def test_independent_body_newton_balance_and_recoil(self):
        a=newton_cartesian((3.,-1.))
        self.close_tuple(a,(-2/3,11/3,1/6))
        self.close_tuple(residual(a,(3.,-1.)),(0.,0.,0.))
        self.assertAlmostEqual(momentum_1d(a),0.)
        self.assertNotEqual(a[0],0)

    def test_external_force_enters_base_and_local_rows(self):
        a=newton_cartesian((3.,-1.),5.)
        self.close_tuple(residual(a,(3.,-1.),5.),(0.,0.,0.))
        self.assertAlmostEqual(momentum_1d(a),5.)
        self.assertAlmostEqual(residual(a,(3.,-1.))[0],5.)

    def test_central_pair_conserves_linear_and_angular(self):
        p=((-0.3,.2),(.5,.8))
        v=((.45,-.2),(-.6,.35))
        masses=(1.2,2.1)
        p0,h0=momentum_pair(p,v,masses)
        for _ in range(30):
            p,v=step_pair(p,v,masses,.02,((0.,0.),(0.,0.)))
        pn,hn=momentum_pair(p,v,masses)
        self.close_tuple(pn,p0)
        self.assertAlmostEqual(hn,h0,places=10)
        self.assertNotEqual(v,((.45,-.2),(-.6,.35)))

    def test_zero_net_force_external_couple_changes_angular_momentum(self):
        p=((-0.3,.2),(.5,.8))
        v=((.45,-.2),(-.6,.35))
        masses=(1.2,2.1)
        f=((-1.,2.),(1.,-2.))
        p0,h0=momentum_pair(p,v,masses)
        pn,vn=step_pair(p,v,masses,.02,f)
        p1,h1=momentum_pair(pn,vn,masses)
        self.close_tuple(p1,p0)
        self.assertAlmostEqual(h1-h0,-.044,places=10)
        self.assertAlmostEqual(h1-h0,.02*sum(cross(pi,fi) for pi,fi in zip(p,f)))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for force in (0.,5.):
            a=newton_cartesian((3.,-1.),force)
            print("F_ext",force,"a",a,"base-residual",residual(a,(3.,-1.),force)[0],
                  "Pdot",momentum_1d(a))
        print("forced base trajectory residual",residual((0.,2.,1.),(2.,2.)))
    else:
        unittest.main()
