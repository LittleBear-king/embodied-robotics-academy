"""2-D synthetic bearing EKF: relative position, fixed origin, no devices."""
import argparse
import math
import unittest
import numpy as np

D2R=math.pi/180
R2D=1/D2R
MIN_RANGE=1e-6


def wrap(angle):
    return (angle+math.pi)%(2*math.pi)-math.pi


def bearing(p):
    x,y=np.asarray(p,dtype=float)
    r2=x*x+y*y
    if not np.isfinite(r2) or r2 <= MIN_RANGE**2:
        raise ValueError("bearing undefined or below fixture range")
    return math.atan2(y,x),np.array([[-y/r2,x/r2]])


def covariance(p):
    p=np.asarray(p,dtype=float)
    if p.shape!=(2,2) or not np.all(np.isfinite(p)) or not np.allclose(p,p.T,atol=1e-12,rtol=0):
        raise ValueError("invalid covariance shape, values, or symmetry")
    if np.min(np.linalg.eigvalsh(p)) < -1e-12:
        raise ValueError("non-PSD covariance")
    return p


def update(m,p,z,r,raw=False):
    p=covariance(p)
    m=np.asarray(m,dtype=float)
    if m.shape!=(2,) or not np.all(np.isfinite(m)) or not np.isfinite(r) or r<=0:
        raise ValueError("invalid position or bearing variance")
    if z is None:
        return m.copy(),p.copy(),None,None
    if not np.isfinite(z):
        raise ValueError("invalid bearing")
    h,H=bearing(m)
    innovation=z-h if raw else wrap(z-h)
    s=(H@p@H.T)[0,0]+r
    k=p@H.T/s
    after=m+k[:,0]*innovation
    a=np.eye(2)-k@H
    post=a@p@a.T + r*(k@k.T)
    return after,post,innovation,k[:,0]


def predict(m,p,control,q):
    return np.asarray(m)+np.asarray(control),covariance(p)+covariance(q)


def fixture():
    th=179*D2R
    m=4*np.array([math.cos(th),math.sin(th)])
    p=.25*np.eye(2)
    return m,p,-179*D2R,(3*D2R)**2


class Checks(unittest.TestCase):
    def test_wrap_boundary_and_period(self):
        self.assertAlmostEqual(wrap((-179-179)*D2R)*R2D,2)
        self.assertAlmostEqual(wrap((179+179)*D2R)*R2D,-2)
        self.assertEqual(wrap(math.pi),-math.pi)
        self.assertAlmostEqual(wrap(.7+6*math.pi),.7)

    def test_derivatives_use_local_circular_difference(self):
        for p in ((3.,4.),(-4.,0.),(-4.,.002)):
            h,H=bearing(p)
            cols=[]
            for e in np.eye(2)*1e-5:
                cols.append(wrap(bearing(np.array(p)+e)[0]-bearing(np.array(p)-e)[0])/2e-5)
            np.testing.assert_allclose(H[0],cols,atol=1e-9)
            self.assertAlmostEqual(float(H[0]@p),0)

    def test_wrapped_update_against_independent_tangent(self):
        m,p,z,r=fixture()
        a,c,v,k=update(m,p,z,r)
        theta=179*D2R
        tangent=np.array([-math.sin(theta),math.cos(theta)])
        gain=.25/4/(.25/16+r)
        np.testing.assert_allclose(a,m+tangent*gain*2*D2R,atol=1e-12)
        self.assertAlmostEqual(v*R2D,2)
        np.testing.assert_allclose(c,c.T,atol=1e-14)
        self.assertGreater(np.min(np.linalg.eigvalsh(c)),0)
        radial=m/4
        self.assertAlmostEqual(float(radial@c@radial),.25)
        self.assertGreater(np.linalg.norm(update(m,p,z,r,raw=True)[0]-m),20)
        self.assertLess(np.linalg.norm(a-m),.15)

    def test_no_report_preserves_predicted_not_previous(self):
        m,p,_,r=fixture()
        pred,cov=predict(m,p,(.4,.1),.03*np.eye(2))
        a,c,v,k=update(pred,cov,None,r)
        np.testing.assert_allclose(a,pred)
        np.testing.assert_allclose(c,cov)
        self.assertIsNone(v)
        self.assertIsNone(k)

    def test_refuse_zero_range_and_invalid_covariance(self):
        with self.assertRaisesRegex(ValueError,"bearing undefined"):
            update((0.,0.),np.eye(2),0.,.01)
        with self.assertRaisesRegex(ValueError,"bearing undefined"):
            bearing((1e-7,0.))
        with self.assertRaisesRegex(ValueError,"PSD"):
            update((1.,0.),np.diag([1.,-1.]),0.,.01)

    def test_consistency_after_relinearized_angle(self):
        m,p,z,r=fixture()
        a,_,_,_=update(m,p,z,r)
        self.assertLess(abs(wrap(z-bearing(a)[0])),.4*D2R)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    opts=p.parse_args()
    if opts.test:
        unittest.main(argv=["bearing_ekf.py"],verbosity=2)
    else:
        m,p,z,r=fixture()
        for item in (False,True):
            a,c,v,k=update(m,p,z,r,raw=item)
            print("raw-negative-control" if item else "wrapped", "innovation degrees",v*R2D,
                  "posterior",a,"shift",np.linalg.norm(a-m),
                  "remaining wrapped error degrees",wrap(z-bearing(a)[0])*R2D)
