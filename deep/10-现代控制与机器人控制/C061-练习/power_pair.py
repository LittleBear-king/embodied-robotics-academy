"""Exact rigid-body twist/wrench convention witnesses, no devices."""
import sys
import unittest

R=((0,-1,0),(1,0,0),(0,0,1))
P=(1,2,3)
IDENT=((1,0,0),(0,1,0),(0,0,1))
V=((1,-2,3),(4,0,1))
W=((2,1,0),(-1,3,2))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def add(a,b):
    return tuple(x+y for x,y in zip(a,b,strict=True))


def neg(a):
    return tuple(-x for x in a)


def cross(a,b):
    x,y,z=a
    u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u


def mv(r,x):
    return tuple(dot(row,x) for row in r)


def inverse(r,p):
    rt=tuple(zip(*r,strict=True))
    return rt,neg(mv(rt,p))


def twist(r,p,z):
    angular,linear=z
    omega=mv(r,angular)
    return omega,add(mv(r,linear),cross(p,omega))


def wrench(r,p,w):
    torque,force=w
    f=mv(r,force)
    return add(mv(r,torque),cross(p,f)),f


def power(v,w):
    return dot(v[0],w[0])+dot(v[1],w[1])


def velocity_at(z,p):
    return add(z[1],cross(z[0],p))


class Evidence(unittest.TestCase):
    def test_hand_checked_ninety_degree_and_translation(self):
        v=twist(R,P,V)
        w=wrench(R,P,W)
        self.assertEqual(v,((2,1,3),(3,7,-2)))
        self.assertEqual(w,((6,-9,5),(-3,-1,2)))
        self.assertEqual(power(v,w),-2)
        self.assertEqual(power(V,W),-2)

    def test_independent_physical_point_and_force_line(self):
        x=(2,-1,4)
        f=(3,4,-2)
        xa=add(mv(R,x),P)
        self.assertEqual(velocity_at(twist(R,P,V),xa),
                         mv(R,velocity_at(V,x)))
        fA=mv(R,f)
        self.assertEqual(wrench(R,P,(cross(x,f),f)),
                         (cross(xa,fA),fA))
        self.assertEqual(power(V,(cross(x,f),f)),dot(f,velocity_at(V,x)))

    def test_round_trip_and_pure_rotation(self):
        ri,pi=inverse(R,P)
        self.assertEqual(twist(ri,pi,twist(R,P,V)),V)
        self.assertEqual(wrench(ri,pi,wrench(R,P,W)),W)
        self.assertEqual(twist(R,(0,0,0),V),tuple(mv(R,x) for x in V))
        self.assertEqual(wrench(R,(0,0,0),W),tuple(mv(R,x) for x in W))

    def test_power_alone_can_pass_wrong_shared_convention(self):
        bad_v=twist(R,neg(P),V)
        bad_w=wrench(R,neg(P),W)
        self.assertEqual(power(bad_v,bad_w),power(V,W))
        self.assertNotEqual(velocity_at(bad_v,P),mv(R,V[1]))
        self.assertNotEqual(power(bad_v,wrench(R,P,W)),power(V,W))

    def test_twist_linear_not_same_as_b_origin_velocity(self):
        omega=(0,0,1)
        p=(2,0,0)
        z=twist(IDENT,p,(omega,(0,0,0)))
        self.assertEqual(z[1],(0,-2,0))
        self.assertEqual(velocity_at(z,p),(0,0,0))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        print("V_A",twist(R,P,V))
        print("W_A",wrench(R,P,W))
        print("powers",power(V,W),power(twist(R,P,V),wrench(R,P,W)))
    else:
        unittest.main()
