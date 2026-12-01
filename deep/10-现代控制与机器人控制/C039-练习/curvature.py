"""Exact synthetic iLQR/DDP one-stage test; no external IO."""
from fractions import Fraction as F
import unittest


def next_state(x,u):
    return x+u+3*u*u


def cost(x,u):
    y=next_state(x,u)
    return (u*u+y*y)/2


def local(x,u,full):
    y=next_state(x,u)
    b=1+6*u
    g=u+y*b
    h=1+b*b+(6*y if full else 0)
    return g,h


def propose(g,h,regularizer=F(0)):
    if h+regularizer <= 0:
        raise ValueError("not a positive control Hessian")
    return -g/(h+regularizer)


def reduction(x,u,g,h,d):
    return -g*d-h*d*d/2, cost(x,u)-cost(x,u+d)


def accept(x,u,g,d):
    return cost(x,u+d)<=cost(x,u)+g*d/10


def witness():
    x,u=F(1),F(0)
    def branch(full):
        g,h=local(x,u,full)
        delta=propose(g,h)
        return g,h,delta,reduction(x,u,g,h,delta),accept(x,u,g,delta)
    return branch(False),branch(True)


class Test(unittest.TestCase):
    def test_two_hand_directions_and_truth(self):
        i,d=witness()
        self.assertEqual(i,(1,2,F(-1,2),(F(1,4),F(-13,32)),False))
        self.assertEqual(d,(1,8,F(-1,8),(F(1,16),F(551,8192)),True))

    def test_independent_exact_expansion_coefficients(self):
        for x in (F(1),F(0),F(-1)):
            for step in (F(1,7),F(-2,7)):
                g,h=local(x,F(0),True)
                difference=cost(x,step)-cost(x,F(0))
                self.assertEqual(difference, g*step+h*step*step/2+3*step**3+F(9,2)*step**4)

    def test_accepted_shortened_ilqr_is_same_control_not_same_prediction(self):
        x,u=F(1),F(0)
        a=F(1,4)
        g,h=local(x,u,False)
        p=propose(g,h)
        self.assertFalse(accept(x,u,g,p))
        self.assertTrue(accept(x,u,g,p/2))
        self.assertTrue(accept(x,u,g,a*p))
        self.assertEqual(reduction(x,u,g,h,a*p),(F(7,64),F(551,8192)))
        G,H=local(x,u,True)
        self.assertEqual(propose(G,H),a*p)
        self.assertEqual(reduction(x,u,G,H,a*p)[0],F(1,16))

    def test_negative_curvature_refused_then_regularized(self):
        x,u=F(-1),F(0)
        g,h=local(x,u,True)
        self.assertEqual((g,h),(-1,-4))
        self.assertGreater(g*(-g/h),0) # Formal stationary point is ascent.
        with self.assertRaises(ValueError):
            propose(g,h)
        d=propose(g,h,F(6))
        self.assertEqual(d,F(1,2))
        self.assertTrue(accept(x,u,g,d))
        self.assertEqual(reduction(x,u,g,h,d)[1],F(11,32))

    def test_both_match_at_zero_value_gradient(self):
        self.assertEqual(local(F(0),F(0),False),local(F(0),F(0),True))
        self.assertEqual(propose(*local(F(0),F(0),True)),0)


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        for n,w in zip(("iLQR","DDP"),witness()):
            print(n,"g,h,d,(pred,actual),accepted",w)
        i,_=witness()
        print("iLQR shortened trial",reduction(F(1),F(0),i[0],i[1],i[2]/4))
    else:
        unittest.main()
