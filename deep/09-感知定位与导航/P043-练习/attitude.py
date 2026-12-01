"""Synthetic Hamilton quaternion convention: wxyz, active, right/local injection."""
from math import hypot, isfinite, sin, cos, atan2, pi
import unittest


def normalized(q):
    if len(q)!=4 or not all(map(isfinite,q)):
        raise ValueError("invalid quaternion")
    scale=max(map(abs,q))
    if scale <= 1e-12:
        raise ValueError("quaternion too small for this fixture")
    r=tuple(x/scale for x in q)
    n=hypot(*r)
    return tuple(x/n for x in r)


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def neg(q):
    return tuple(-x for x in q)


def qmul(a,b):
    u,v=a[1:],b[1:]
    w=cross(u,v)
    return (a[0]*b[0]-dot(u,v),*(a[0]*y+b[0]*x+z for x,y,z in zip(u,v,w)))


def conj(q):
    return q[0],*neg(q[1:])


def rotation(q,v):
    q=normalized(q)
    return qmul(qmul(q,(0,*v)),conj(q))[1:]


def rodrigues(phi,v):
    """Independent axis-angle vector oracle."""
    angle=hypot(*phi)
    if angle==0:
        return tuple(v)
    a=tuple(x/angle for x in phi)
    d=dot(a,v)
    return tuple(x*cos(angle)+y*sin(angle)+z*d*(1-cos(angle))
                 for x,y,z in zip(v,cross(a,v),a))


def exp_rotation(phi):
    if len(phi)!=3 or not all(map(isfinite,phi)):
        raise ValueError("invalid tangent vector")
    angle=hypot(*phi)
    r=0.5 if angle==0 else sin(angle/2)/angle
    return normalized((cos(angle/2),*(r*x for x in phi)))


def short_log(q):
    q=normalized(q)
    if abs(q[0])<=1e-12:
        raise ValueError("relative rotation near pi is branch ambiguous in this fixture")
    if q[0]<0:
        q=neg(q)
    v=q[1:]
    n=hypot(*v)
    a=2 if n==0 else 2*atan2(n,q[0])/n
    return tuple(a*x for x in v)


def right_innov(prior,observed):
    return short_log(qmul(conj(normalized(prior)),normalized(observed)))


def inject(prior,delta):
    return normalized(qmul(normalized(prior),exp_rotation(delta)))


def wrong_static_innov(prior,observed):
    """Intentional negative control: treating absolute discrepancy as angular error."""
    return tuple(2*(b-a) for a,b in zip(normalized(prior)[1:],normalized(observed)[1:]))


class Tests(unittest.TestCase):
    def vec(self,a,b,places=11):
        self.assertEqual(len(a),len(b))
        for x,y in zip(a,b):
            self.assertAlmostEqual(x,y,places)

    def test_orientation_matches_independent_vector_map(self):
        for phi in ((0,0,0),(0,0,pi/2),(.1,.2,-.3),(-.6,0,.4)):
            q=exp_rotation(phi)
            for e in ((1,0,0),(0,1,0),(0,0,1),(1,-2,3)):
                self.vec(rotation(q,e),rodrigues(phi,e))
                self.vec(rotation(neg(q),e),rodrigues(phi,e))
        self.vec(rotation(exp_rotation((0,0,pi/2)),(1,0,0)),(0,1,0))

    def test_antipodal_observation_means_no_static_motion(self):
        q=exp_rotation((0,0,pi/3))
        for m in (q,neg(q),tuple(-10*x for x in q)):
            d=right_innov(q,m)
            self.vec(d,(0,0,0))
            self.vec(rotation(inject(q,d),(1,0,0)),rotation(q,(1,0,0)))
        bad=wrong_static_innov(q,neg(q))
        self.assertGreater(hypot(*bad),1)
        changed=rotation(inject(q,bad),(1,0,0))
        baseline=rotation(q,(1,0,0))
        self.assertGreater(hypot(*(a-b for a,b in zip(changed,baseline))),1)

    def test_right_local_coordinates_not_left_global(self):
        q=exp_rotation((0,0,pi/2))
        local=(0.02,0,0)
        observed=inject(q,local)
        self.vec(right_innov(q,observed),local)
        self.vec(right_innov(neg(q),observed),local)
        self.vec(short_log(qmul(observed,conj(q))),(0,0.02,0))
        e=(0,0,1)
        self.vec(rotation(observed,e),rodrigues((0,0,pi/2),rodrigues(local,e)))

    def test_small_angle_half_factor_and_approximation(self):
        for u in (1e-4,2e-4,4e-4):
            q=exp_rotation((u,0,0))
            self.assertAlmostEqual(q[1],u/2,11)
            self.assertAlmostEqual(short_log(q)[0],u,13)
        err=lambda x: x-2*exp_rotation((x,0,0))[1]
        self.assertAlmostEqual(err(0.02)/err(0.01),8,3)

    def test_norm_zero_nonfinite_and_pi_boundary(self):
        q=exp_rotation((.1,-.2,.25))
        self.assertAlmostEqual(hypot(*inject(tuple(1e100*x for x in q),(0,0,0))),1)
        for wrong in ((0,0,0,0),(1e-20,0,0,0),(1,0,float("nan"),0)):
            with self.assertRaises(ValueError):
                normalized(wrong)
        with self.assertRaises(ValueError):
            short_log(exp_rotation((pi,0,0)))
        self.vec(short_log(exp_rotation((pi-1e-4,0,0))),(pi-1e-4,0,0))
        self.vec(short_log(exp_rotation((pi+1e-4,0,0))),(-pi+1e-4,0,0))


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        q=exp_rotation((0,0,pi/3))
        print("static alternating signs",right_innov(q,neg(q)))
        print("wrong Euclidean subtraction",wrong_static_innov(q,neg(q)))
        basis=exp_rotation((0,0,pi/2)); corrected=inject(basis,(.02,0,0))
        print("local / world",right_innov(basis,corrected),short_log(qmul(corrected,conj(basis))))
    else:
        unittest.main()
