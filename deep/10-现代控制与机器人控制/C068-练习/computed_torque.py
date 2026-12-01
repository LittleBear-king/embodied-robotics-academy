"""Synthetic acceleration-feedback signatures, no device interfaces."""
from dataclasses import dataclass
from math import cos, sin, copysign
import sys
import unittest


@dataclass(frozen=True)
class Model:
    mass: float = 2.
    gravity: float = 1.4
    viscous: float = .18
    coulomb: float = .27

    def bias(self, q, v):
        return self.gravity*sin(q)+self.viscous*v+(copysign(self.coulomb,v) if v else 0.)


TRUE=Model()
BAD_M=Model(mass=2.8)
BAD_G=Model(gravity=.9)
BAD_F=Model(viscous=.12,coulomb=.12)


def snapshot(q,v,virtual,hat=TRUE,actual=TRUE,limit=None):
    torque=hat.mass*virtual+hat.bias(q,v)
    applied=torque if limit is None else max(-limit,min(limit,torque))
    phys=(applied-actual.bias(q,v))/actual.mass
    defect=(hat.mass-actual.mass)*virtual+hat.bias(q,v)-actual.bias(q,v)
    return phys,torque,applied,defect


def desired(t):
    return .5+.45*sin(1.6*t), .72*cos(1.6*t), -1.152*sin(1.6*t)


def simulate(hat,dt=.002):
    q,v=desired(0.)[:2]
    worst=0.
    lost=0.
    for i in range(round(4/dt)):
        ref,spd,acc=desired(i*dt)
        virtual=acc+10*(ref-q)+5*(spd-v)
        realized,_,_,defect=snapshot(q,v,virtual,hat)
        lost=max(lost,abs(defect))
        v+=dt*realized
        q+=dt*v
        worst=max(worst,abs(q-desired((i+1)*dt)[0]))
    return worst,lost


class Evidence(unittest.TestCase):
    def test_independent_inertial_signed_excitation(self):
        data=[snapshot(.6,.7,nu,BAD_M) for nu in (-3,0,3)]
        for nu,(a,_,_,d) in zip((-3,0,3),data):
            self.assertAlmostEqual(d,.8*nu)
            self.assertAlmostEqual(a-nu,.4*nu)

    def test_even_in_speed_gravity_angles(self):
        for v in (-.5,.5):
            self.assertAlmostEqual(snapshot(.4,v,0.,BAD_G)[3],-.5*sin(.4))
            self.assertAlmostEqual(snapshot(-.4,v,0.,BAD_G)[3],+.5*sin(.4))
        self.assertAlmostEqual(snapshot(0.,0.,0.,BAD_G)[3],0.)

    def test_odd_in_velocity_friction_and_magnitude_slope(self):
        plus=snapshot(.5,.5,0.,BAD_F)[3]
        minus=snapshot(.5,-.5,0.,BAD_F)[3]
        high=snapshot(.5,1.,0.,BAD_F)[3]
        self.assertAlmostEqual(plus,-.18)
        self.assertAlmostEqual(minus,+.18)
        self.assertAlmostEqual(high-plus,-.03)

    def test_saturation_adds_separate_deficit(self):
        phys,tau,applied,d=snapshot(0.,0.,3.,limit=4.)
        self.assertEqual((phys,tau,applied,d),(2.,6.,4.,0.))
        self.assertAlmostEqual(TRUE.mass*(phys-3.),d+applied-tau)

    def test_short_trajectory_exact_baseline_and_mismatch(self):
        exact,lost=simulate(TRUE)
        finer,_=simulate(TRUE,.001)
        self.assertEqual(lost,0.)
        self.assertLess(finer,exact*.6)
        for m in (BAD_M,BAD_G,BAD_F):
            err,defect=simulate(m)
            self.assertGreater(err,5*exact)
            self.assertGreater(defect,.12)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for name,model in (("matched",TRUE),("inertia",BAD_M),("gravity",BAD_G),("friction",BAD_F)):
            print(name,"max |q_error|, max |torque_defect|",simulate(model))
    else:
        unittest.main()
