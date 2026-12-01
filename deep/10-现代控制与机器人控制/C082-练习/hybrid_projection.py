"""Offline tilted-plane projectors and a small constrained-dynamics oracle."""
from math import hypot, isfinite
import sys
import unittest

N=(.6,.8)
M=(2.,1.)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def add(a,b):
    return tuple(x+y for x,y in zip(a,b))


def scale(t,a):
    return tuple(t*x for x in a)


def apply_m(x):
    return tuple(a*b for a,b in zip(M,x))


def inv_m(x):
    return tuple(a/b for a,b in zip(x,M))


def split(x,n=N):
    if not all(isfinite(a) for a in (*x,*n)) or abs(hypot(*n)-1)>1e-10:
        raise ValueError("finite vector and a unit normal required")
    force=scale(dot(n,x),n)
    return add(x,scale(-1,force)),force


def overlap(direction_a,direction_b):
    """Norm of the product of two rank-one orthogonal projectors."""
    for axis in (direction_a,direction_b):
        if abs(hypot(*axis)-1)>1e-10:
            raise ValueError("unit axes required")
    return abs(dot(direction_a,direction_b))


def ideal_cmd(motion,lambda_ref,active=True):
    if not active or not isfinite(lambda_ref) or lambda_ref<0:
        raise ValueError("no compressive force command outside active contact")
    a,_=split(motion)
    return add(apply_m(a),scale(-lambda_ref,N))


def constrained_oracle(u):
    # M*a=u+lambda*N, N*a=0 with bilateral algebra.
    lam=-dot(N,inv_m(u))/dot(N,inv_m(N))
    return inv_m(add(u,scale(lam,N))),lam


class Evidence(unittest.TestCase):
    def pair(self,a,b):
        for x,y in zip(a,b):
            self.assertAlmostEqual(x,y,places=10)

    def test_independent_tilted_axes_and_projector_idempotence(self):
        t,n=split((3.,4.))
        self.pair(t,(0.,0.))
        self.pair(n,(3.,4.))
        x=(2.,1.)
        t,n=split(x)
        self.pair(t,(.8,-.6))
        self.pair(add(t,n),x)
        self.assertAlmostEqual(dot(t,n),0.)
        self.pair(split(t)[0],t)
        self.pair(split(n)[1],n)
        self.pair(split(t)[1],(0.,0.))

    def test_world_axes_do_not_match_tilted_contact_frame(self):
        self.assertAlmostEqual(dot((1.,0.),N),.6)
        self.pair(split((0.,1.))[0],(-.48,.36))
        self.assertAlmostEqual(dot(split((1.,0.))[0],N),0.)
        self.assertAlmostEqual(overlap((1.,0.),N),.6)
        self.assertAlmostEqual(overlap((-.8,.6),N),0.)
        self.assertAlmostEqual(overlap(N,scale(-1.,N)),1.)

    def test_orthogonal_force_vector_can_have_normal_free_acceleration(self):
        tangent=(-.8,.6)
        self.assertAlmostEqual(dot(N,tangent),0.)
        self.assertAlmostEqual(dot(N,inv_m(tangent)),.24)
        _,normal=constrained_oracle(tangent)
        self.assertAlmostEqual(normal,-.24/.82)

    def test_coupled_cmd_matches_independent_acceleration_and_reaction(self):
        tangent_motion=(-1.6,1.2)
        command=ideal_cmd(add(tangent_motion,scale(3.,N)),5.)
        self.pair(command,(-6.2,-2.8))
        a,lam=constrained_oracle(command)
        self.pair(a,tangent_motion)
        self.assertAlmostEqual(lam,5.)
        self.assertAlmostEqual(dot(a,N),0.)

    def test_incompatible_or_unknown_contact_input_rejected(self):
        with self.assertRaises(ValueError):
            ideal_cmd((1.,3.),5.,active=False)
        with self.assertRaises(ValueError):
            ideal_cmd((1.,3.),-1.)
        with self.assertRaises(ValueError):
            split((1.,2.),(3.,4.))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        u=ideal_cmd((-1.6,1.2),5.)
        print("press-and-track command",u,"contact solution",constrained_oracle(u))
        print("pure tangent drive",constrained_oracle((-.8,.6)))
    else:
        unittest.main()
