"""Synthetic two-inertia series elasticity; explicit indistinguishable assumptions."""
import sys
from math import exp
import unittest

JM, JL, K, B, BM, BL = .04,.16,25.,.6,.03,.08


def spring(qm, ql, wm, wl, k=K, b=B):
    return k*(qm-ql)+b*(wm-wl)


def accelerations(state,um,external):
    qm,ql,wm,wl=state
    ts=spring(*state)
    return ((um-BM*wm-ts)/JM,(ts+external-BL*wl)/JL)


def storage(s):
    qm,ql,wm,wl=s
    return (JM*wm**2+JL*wl**2+K*(qm-ql)**2)/2


def hidden_history(t,c):
    """Fixed qm=wm=0, exact known applied motor torque 1 Nm."""
    e=1/K+c*exp(-K*t/B)
    ed=-(K/B)*c*exp(-K*t/B)
    edd=(K/B)**2*c*exp(-K*t/B)
    s=(0.,-e,0.,-ed)
    ext=JL*(-edd)+BL*(-ed)-1
    return s,ext


class Evidence(unittest.TestCase):
    def test_independent_numeric_torques_dynamic(self):
        s=(.24,.20,.4,-.1)
        ts=spring(*s)
        self.assertAlmostEqual(ts,1.3)
        self.assertAlmostEqual(K*(s[0]-s[1]),1.)
        am,al=accelerations(s,1.5,-.4)
        self.assertAlmostEqual(am,4.7)
        self.assertAlmostEqual(al,5.675)
        self.assertAlmostEqual(1.5-BM*s[2]-JM*am,ts)

    def test_zero_offset_stiffness_and_omitted_damping_split(self):
        qm,ql,wm,wl=(.24,.20,.4,-.1)
        actual=spring(qm,ql,wm,wl)
        estimate=spring(qm+.01,ql,wm,wl,k=30.,b=0.)
        self.assertAlmostEqual(estimate-actual,.2)
        self.assertAlmostEqual(estimate-actual,5*.04+30*.01-.6*.5)
        self.assertAlmostEqual(spring(.01,0.,0.,0.)-spring(0.,0.,0.,0.),.25)

    def test_motor_only_single_snapshot_not_displacement(self):
        s1=(.2,.16,.3,.3)
        s2=(.2,.12,.3,.3)
        self.assertEqual((s1[0],s1[2]),(s2[0],s2[2]))
        self.assertAlmostEqual(spring(*s1),1.)
        self.assertAlmostEqual(spring(*s2),2.)

    def test_same_full_motor_history_known_input_with_unknown_load(self):
        for t in (0.,.01,.025,.05):
            a,f0=hidden_history(t,0.)
            b,f1=hidden_history(t,.01)
            self.assertEqual((a[0],a[2]),(b[0],b[2]))
            self.assertNotAlmostEqual(a[1],b[1])
            self.assertNotAlmostEqual(f0,f1)
            self.assertAlmostEqual(spring(*a),1.)
            self.assertAlmostEqual(spring(*b),1.)
            self.assertAlmostEqual(accelerations(a,1.,f0)[0],0.)
            self.assertAlmostEqual(accelerations(b,1.,f1)[0],0.)
            self.assertAlmostEqual(accelerations(a,1.,f0)[1],0.)
            self.assertAlmostEqual(accelerations(b,1.,f1)[1],
                                   -(K/B)**2*.01*exp(-K*t/B))

    def test_independent_storage_difference_checks_both_ports_and_dissipation(self):
        s=(.24,.20,.4,-.1)
        u,f=1.5,-.4
        am,al=accelerations(s,u,f)
        qm,ql,wm,wl=s
        flow=(wm,wl,am,al)
        h=1e-5
        ep=storage(tuple(a+h*b for a,b in zip(s,flow)))
        en=storage(tuple(a-h*b for a,b in zip(s,flow)))
        derivative=(ep-en)/(2*h)
        supplied=u*wm+f*wl
        loss=BM*wm**2+BL*wl**2+B*(wm-wl)**2
        self.assertAlmostEqual(derivative,supplied-loss,places=9)
        self.assertGreater(abs(derivative-supplied),.15)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        s=(.24,.20,.4,-.1)
        print("spring",spring(*s),"pure deflection",25*(s[0]-s[1]),
              "accelerations",accelerations(s,1.5,-.4))
        for c in (0.,.01):
            x,f=hidden_history(.02,c)
            print("same measured motor history; load",x[1],"external",f,
                  "transmitted torque",spring(*x))
    else:
        unittest.main()
