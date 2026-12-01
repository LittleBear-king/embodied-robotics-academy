"""Synthetic inertial velocity constraints; not a detector or deployment controller."""
from dataclasses import dataclass
import argparse
import unittest
import numpy as np

DT=.1
BIAS=.15
H=np.array([[0.,1.,0.]])
Q=np.diag([1e-7,2e-5,1e-6])
R=.0025


@dataclass(frozen=True)
class Event:
    a: float
    value: float
    usable: bool | None
    truth_p: float
    truth_v: float


def make_tape(case,n=80):
    options={"static":(0.,0.,True), "rolling":(1.,1.,True),
             "wheel-slip":(0.,1.25,False), "false-static":(1.,0.,False),
             "unverified":(1.,0.,None)}
    v,reported,usable=options[case]
    return [Event(BIAS,reported,usable,(i+1)*DT*v,v) for i in range(n)]


def dynamics(dt):
    return np.array([[1.,dt,-dt*dt/2],[0.,1.,-dt],[0.,0.,1.]]),np.array([dt*dt/2,dt,0.])


def expect(x,P,a,dt=DT):
    if not np.isfinite(dt) or dt<=0:
        raise ValueError("invalid time interval")
    F,B=dynamics(dt)
    return F@x+B*a,F@P@F.T+Q


def correct(x,P,value):
    d=float(value-(H@x)[0])
    k=P@H.T/((H@P@H.T)[0,0]+R)
    G=np.eye(3)-k@H
    return x+k[:,0]*d,G@P@G.T+R*(k@k.T),d


def run(events,policy,origin=0.):
    x=np.array([origin,0.,0.])
    P=np.diag([.35,.4,.1])
    out=[]
    for e in events:
        x,P=expect(x,P,e.a)
        if policy=="blind" or (policy=="gated" and e.usable is True):
            x,P,d=correct(x,P,e.value)
            status="update"
        elif policy=="none":
            status,d="prediction",None
        elif policy=="gated":
            status,d=("rejected" if e.usable is False else "unverified"),None
        else:
            raise ValueError("unsupported policy")
        out.append((x.copy(),P.copy(),status,d))
    return out


class Checks(unittest.TestCase):
    def test_constant_static_valid_and_bias(self):
        e=make_tape("static")
        stopped,open_loop=[run(e,k)[-1] for k in ("gated","none")]
        self.assertLess(abs(stopped[0][1]),.02)
        self.assertLess(abs(stopped[0][2]-BIAS),.02)
        self.assertAlmostEqual(open_loop[0][1],1.2)
        self.assertAlmostEqual(open_loop[0][0],4.8)
        self.assertLess(stopped[1][1,1],open_loop[1][1,1])

    def test_rolling_nominal_and_slip_false_confidence(self):
        q=run(make_tape("rolling"),"gated")[-1]
        self.assertLess(abs(q[0][1]-1),.03)
        bad=make_tape("wheel-slip")
        blind,gate=[run(bad,k)[-1] for k in ("blind","gated")]
        self.assertGreater(abs(blind[0][0]),9)
        self.assertGreater(abs(blind[0][1]),1.15)
        self.assertLess(blind[1][1,1],gate[1][1,1])
        self.assertEqual((gate[2],gate[3]),("rejected",None))

    def test_constant_speed_imu_does_not_identify_static(self):
        a,b=make_tape("static"),make_tape("false-static")
        self.assertEqual([e.a for e in a],[e.a for e in b])
        np.testing.assert_allclose(run(a,"blind")[-1][0],run(b,"blind")[-1][0])
        self.assertGreater(abs(run(b,"blind")[-1][0][0]-b[-1].truth_p),7.9)

    def test_abs_origin_is_null_and_offset_invariant(self):
        F,B=dynamics(DT)
        obs=np.vstack([H@np.linalg.matrix_power(F,k) for k in range(4)])
        self.assertEqual(np.linalg.matrix_rank(obs),2)
        np.testing.assert_allclose(obs@np.array([1.,0.,0.]),0)
        a=run(make_tape("static"),"gated",0)
        b=run(make_tape("static"),"gated",10)
        for p,q in zip(a,b):
            np.testing.assert_allclose(q[0]-p[0],[10,0,0],atol=1e-12)
            np.testing.assert_allclose(p[1],q[1],atol=1e-12)

    def test_unverified_is_predictions_not_fake_zero(self):
        tape=make_tape("unverified")
        a,b=run(tape,"gated"),run(tape,"none")
        for p,q in zip(a,b):
            np.testing.assert_array_equal(p[0],q[0])
            np.testing.assert_array_equal(p[1],q[1])
            self.assertEqual((p[2],p[3]),("unverified",None))

    def test_truth_not_used_and_valid_covariance(self):
        t=make_tape("rolling",20)
        fake=[Event(e.a,e.value,e.usable,e.truth_p+7,e.truth_v-5) for e in t]
        for a,b in zip(run(t,"gated"),run(fake,"gated")):
            np.testing.assert_array_equal(a[0],b[0])
            np.testing.assert_allclose(a[1],a[1].T,atol=1e-12)
            self.assertGreaterEqual(np.linalg.eigvalsh(a[1])[0],0)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["velocity_constraints.py"],verbosity=2)
    else:
        for case in ("static","rolling","wheel-slip","false-static","unverified"):
            tape=make_tape(case)
            for policy in ("none","blind","gated"):
                x,P,label,d=run(tape,policy)[-1]
                print(case,policy,label,"state (p, v, b)",x,"vel std",np.sqrt(P[1,1]),
                      "abs errors p/v",(abs(x[0]-tape[-1].truth_p),abs(x[1]-tape[-1].truth_v)))
