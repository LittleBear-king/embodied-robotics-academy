"""Deterministic synthetic input/output linearization witness; no devices."""
import math
import sys
import unittest


def inverse(x,v,z,nu,guard=.02):
    k=1-x*x
    if abs(k)<guard:
        return None
    return (nu-z)/k


def plant(t,state,control,sign=1):
    x,v,z=state
    return v,z+(1-x*x)*control,sign*z+x


def rhs(t,state,sign):
    x,v,z=state
    nu=-x-2*v
    u=inverse(x,v,z,nu)
    if u is None:
        raise ValueError("outside inverse domain")
    return plant(t,state,u,sign)


def add(x,y,s):
    return tuple(a+s*b for a,b in zip(x,y,strict=True))


def evolve(initial,sign=1,end=3,n=600):
    x=initial
    dt=end/n
    for i in range(n):
        t=i*dt
        k1=rhs(t,x,sign)
        k2=rhs(t+dt/2,add(x,k1,dt/2),sign)
        k3=rhs(t+dt/2,add(x,k2,dt/2),sign)
        k4=rhs(t+dt,add(x,k3,dt),sign)
        x=tuple(q+dt*(a+2*b+2*c+d)/6
                for q,a,b,c,d in zip(x,k1,k2,k3,k4,strict=True))
    return x


class Evidence(unittest.TestCase):
    def test_inverse_identity_including_gain_sign_reversal(self):
        for x in (-2,-.8,0,.4,2):
            u=inverse(x,.3,.7,-.4)
            self.assertAlmostEqual(plant(0,(x,.3,.7),u)[1],-.4)
        for x in (-1,1,-.999,.999):
            self.assertIsNone(inverse(x,0,.7,-.4))

    def test_zero_manifold_outputs_exact_hidden_growth(self):
        for z0 in (.25,-.2):
            x,v,z=evolve((0,0,z0),end=4)
            self.assertEqual((x,v),(0,0))
            self.assertAlmostEqual(z,z0*math.exp(4),places=7)

    def test_external_nonzero_decay_hides_internal_growth(self):
        end=3
        x,v,z=evolve((.5,-.5,0),end=end)
        self.assertAlmostEqual(x,.5*math.exp(-end),places=9)
        self.assertAlmostEqual(v,-.5*math.exp(-end),places=9)
        self.assertAlmostEqual(z,.25*(math.exp(end)-math.exp(-end)),places=9)
        self.assertGreater(z,5)

    def test_stable_comparison_and_same_external_chain(self):
        pos=evolve((.5,-.5,0),1)
        neg=evolve((.5,-.5,0),-1)
        self.assertLess(max(abs(a-b) for a,b in zip(pos[:2],neg[:2])),1e-13)
        self.assertAlmostEqual(neg[2],1.5*math.exp(-3),places=9)

    def test_perfect_output_not_same_as_available_compensation(self):
        t=3
        z=.25*math.exp(t)
        self.assertTrue(0<1/(.25)<math.exp(t))
        self.assertGreater(abs(inverse(0,0,z,0)),1)
        self.assertEqual(plant(t,(0,0,z),-1)[1],z-1)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for sign in (1,-1):
            x,v,z=evolve((.5,-.5,0),sign)
            print("internal sign",sign,"external",x,v,"internal",z)
        print("boundary inverse",inverse(1,0,.2,0))
    else:
        unittest.main()
