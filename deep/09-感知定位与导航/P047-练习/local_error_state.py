"""Synthetic planar nominal/error-state handoff. No device or control."""
import argparse
from dataclasses import dataclass
import math
import unittest
import numpy as np

LIMIT=.35
R=.01


def wrap(t):
    return (t+math.pi)%(2*math.pi)-math.pi


def unit(t):
    return np.array([math.cos(t),math.sin(t)])


@dataclass(frozen=True)
class Nominal:
    theta: float
    bias: float


def predict(m,P,rate,h,q=None):
    if h<=0 or not math.isfinite(h):
        raise ValueError("invalid interval")
    if q is None:
        q=np.zeros((2,2))
    F=np.array([[1.,-h],[0.,1.]])
    return Nominal(wrap(m.theta+(rate-m.bias)*h),m.bias),F@P@F.T+q


def correction(m,P,vector):
    if vector is None:
        return m,P.copy(),None,"missing"
    vector=np.asarray(vector,dtype=float)
    if vector.shape!=(2,) or not np.all(np.isfinite(vector)) or abs(np.linalg.norm(vector)-1)>1e-10:
        raise ValueError("invalid unit direction")
    u=unit(m.theta)
    tangent=np.array([-u[1],u[0]])
    d=float(tangent@vector)
    gap=math.atan2(d,float(u@vector))
    if abs(gap)>LIMIT:
        return m,P.copy(),None,"outside-local-range"
    H=np.array([[1.,0.]])
    K=P@H.T/((H@P@H.T)[0,0]+R)
    delta=K[:,0]*d
    A=np.eye(2)-K@H
    post=A@P@A.T+R*K@K.T
    # In SO(2) addition commutes and the local reset Jacobian is the identity.
    new=Nominal(wrap(m.theta+float(delta[0])),m.bias+float(delta[1]))
    return new,post,delta,"injected-reset"


def fixture():
    rate=.28
    h=.5
    m,P=predict(Nominal(0.,0.),np.diag([.035,.020]),rate,h)
    z=unit(.02)
    return m,P,z


class Checks(unittest.TestCase):
    def test_scalar_sign_and_covariance_before_after(self):
        m,P,z=fixture()
        self.assertAlmostEqual(m.theta,.14)
        np.testing.assert_allclose(P,[[.04,-.01],[-.01,.02]],atol=1e-12)
        a,C,d,label=correction(m,P,z)
        self.assertEqual(label,"injected-reset")
        np.testing.assert_allclose(d,[.8*math.sin(-.12),-.2*math.sin(-.12)])
        self.assertAlmostEqual(a.theta,.14+.8*math.sin(-.12))
        self.assertAlmostEqual(a.bias,-.2*math.sin(-.12))
        np.testing.assert_allclose(C,[[.008,-.002],[-.002,.018]],atol=1e-12)
        self.assertGreater(np.min(np.linalg.eigvalsh(C)),0)
        self.assertLess(abs(wrap(a.theta-.02)),abs(wrap(m.theta-.02)))

    def test_local_derivative_and_propagation_sign(self):
        t=.6
        tan=np.array([-math.sin(t),math.cos(t)])
        eps=1e-6
        self.assertAlmostEqual(float(tan@(unit(t+eps)-unit(t-eps)))/(2*eps),1)
        m=Nominal(.3,.04)
        a,_=predict(m,np.eye(2),.2,.4)
        b,_=predict(Nominal(m.theta,m.bias+eps),np.eye(2),.2,.4)
        self.assertAlmostEqual(wrap(b.theta-a.theta)/eps,-.4,places=8)

    def test_wrap_not_a_full_circle(self):
        rad=math.pi/180
        m=Nominal(179*rad,0)
        a,C,d,label=correction(m,np.diag([.04,.02]),unit(-179*rad))
        self.assertEqual(label,"injected-reset")
        self.assertGreater(d[0],0)
        self.assertLess(abs(wrap(a.theta+179*rad)),.5*rad)

    def test_antipodal_small_sine_is_not_local(self):
        m=Nominal(.2,.1)
        P=np.diag([.04,.02])
        for z in (unit(.2+math.pi),unit(.2+.51)):
            b,C,d,label=correction(m,P,z)
            self.assertEqual((b,d,label),(m,None,"outside-local-range"))
            np.testing.assert_array_equal(P,C)

    def test_no_observation_keeps_prediction_and_bad_geometry_refused(self):
        m,P,z=fixture()
        b,C,d,label=correction(m,P,None)
        self.assertEqual((b,d,label),(m,None,"missing"))
        np.testing.assert_array_equal(P,C)
        with self.assertRaises(ValueError):
            correction(m,P,[0.,0.])

    def test_bias_cross_correlation_matters(self):
        m,P,z=fixture()
        a,C,d,_=correction(m,np.diag(np.diag(P)),z)
        self.assertEqual(a.bias,m.bias)
        self.assertAlmostEqual(d[1],0)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["local_error_state.py"],verbosity=2)
    else:
        m,P,z=fixture()
        b,C,d,label=correction(m,P,z)
        print("prior",m,"error radians",wrap(m.theta-.02),"P",P)
        print(label,b,"error radians",wrap(b.theta-.02),"delta",d,"P",C)
        print("antipodal",correction(m,P,-unit(m.theta))[-1])
