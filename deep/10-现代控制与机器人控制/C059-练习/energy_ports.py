"""Exact synthetic dissipation accounting; no hardware."""
from fractions import Fraction as F
import sys
import unittest

R=F(1)
K=F(3)
B=F(1,2)
D=F(2)


def controller(q,v,kd=D):
    return q-K*(q-R)-kd*v


def original(q,v,u,matched=0,unmatched=0):
    return v+unmatched, -q-B*v+u+matched


def storage(q,v):
    return (v*v+K*(q-R)**2)/2


def energy_derivative(q,v,kd=D,matched=0,unmatched=0):
    dq,dv=original(q,v,controller(q,v,kd),matched,unmatched)
    return K*(q-R)*dq+v*dv


def port_feedback(y1,y2,c,kind):
    if kind=="skew":
        return -c*y2,c*y1
    if kind=="damper":
        return -c*(y1-y2),c*(y1-y2)
    if kind=="bad_sign":
        return -c*y2,-c*y1
    raise ValueError("unknown interconnection")


class Evidence(unittest.TestCase):
    def test_shaped_equilibrium_and_matched_supply(self):
        self.assertEqual(original(R,0,controller(R,0)),(0,0))
        self.assertEqual(storage(R,0),0)
        for q,v,w in ((F(2),F(-2),F(1,4)),(F(-1),F(1),F(5,2))):
            self.assertEqual(energy_derivative(q,v,matched=w),-(B+D)*v*v+v*w)

    def test_unmatched_flow_source_at_zero_port_power(self):
        self.assertEqual(energy_derivative(F(2),F(0),matched=100),0)
        self.assertEqual(energy_derivative(F(2),F(0),unmatched=F(1,2)),F(3,2))

    def test_skew_and_relative_damping_vs_wrong_sign(self):
        for y1,y2 in ((2,-1),(1,1),(0,4)):
            a,b=port_feedback(y1,y2,3,"skew")
            self.assertEqual(a*y1+b*y2,0)
            a,b=port_feedback(y1,y2,3,"damper")
            self.assertEqual(a*y1+b*y2,-3*(y1-y2)**2)
        a,b=port_feedback(2,-1,3,"bad_sign")
        self.assertGreater(2*a-b,0)

    def test_damping_sign_and_common_mode(self):
        self.assertGreater(energy_derivative(R,F(1),kd=F(-1)),0)
        self.assertEqual(port_feedback(1,1,3,"damper"),(0,0))

    def test_naive_discrete_representation_can_inject_energy(self):
        # Undamped harmonic plant qdot=v, vdot=-q for energy .5*(q²+v²).
        q,v,dt=F(1),F(1,2),F(1,10)
        h=lambda a,b: (a*a+b*b)/2
        self.assertEqual(h(q+dt*v,v-dt*q),(1+dt**2)*h(q,v))
        # Implicit midpoint, computed independently by solving its 2x2 step.
        d=1+dt**2/4
        midq=((1-dt**2/4)*q+dt*v)/d
        midv=(-dt*q+(1-dt**2/4)*v)/d
        self.assertEqual(h(midq,midv),h(q,v))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        print("matched, v=0",energy_derivative(F(2),F(0),matched=1))
        print("unmatched, v=0",energy_derivative(F(2),F(0),unmatched=F(1,2)))
        print("common mode",port_feedback(1,1,3,"damper"))
    else:
        unittest.main()
