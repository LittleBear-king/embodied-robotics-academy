"""Finite arithmetic only; no model, simulator, data, or optimizer."""
from fractions import Fraction as F
from itertools import product
import json
import math
import sys
import unittest


def td(reward,gamma,next_value,continued):
    if not continued:
        return F(reward)
    if next_value is None:
        raise ValueError("need a valid continuation value")
    return reward+gamma*next_value


def estimates(p,v,targets):
    probs=(1-p,p)
    scores=(-p,1-p)
    delta=tuple(q-v for q in targets)
    return (sum(w*s*d for w,s,d in zip(probs,scores,delta)),
            -sum(w*d for w,d in zip(probs,delta)))


def verify_difference(p,v,q0,q1):
    h=F(1,19)
    def objective(t):
        return (1-t)*q0+t*q1
    def loss(x):
        return ((1-p)*(x-q0)**2+p*(x-q1)**2)/2
    return ((objective(p+h)-objective(p-h))/(2*h)*p*(1-p),
            (loss(v+h)-loss(v-h))/(2*h))


def mistaken_actor(p,v,targets,lr):
    out=F(0)
    for prob,score,y in zip((1-p,p),(-p,1-p),targets):
        updated=v+lr*(y-v)
        out+=prob*score*(y-updated)
    return out


P=F(1,4)
G=F(1,2)
Q=(td(1,G,None,False),td(0,G,10,True))


def report():
    actor, critic=estimates(P,F(0),Q)
    s={"targets":list(map(str,Q)), "actor":str(actor),"critic_grad":str(critic),
       "critic_next":str(-critic/2),
       "premature":str(mistaken_actor(P,F(0),Q,F(1,2))),
       "wrong_timeout":str(estimates(P,0,(1,td(0,G,None,False)))[0]),
       "wrong_terminal":str(estimates(P,0,(td(1,G,8,True),5))[0]),
       "shared_leak":[-1,round(-1-math.log(2),12)], "grid":4*3**3}
    return s


class Test(unittest.TestCase):
    def test_finite_difference(self):
        for p,v,q0,q1 in product((F(1,4),F(1,3),F(1,2),F(3,4)),(-2,0,1),(-1,0,2),(-2,1,3)):
            self.assertEqual(estimates(p,v,(q0,q1)),verify_difference(p,v,q0,q1))

    def test_baseline_invariance(self):
        self.assertEqual(estimates(P,0,Q),(F(3,4),-2))
        self.assertEqual(estimates(P,2,Q),(F(3,4),0))
        self.assertEqual(mistaken_actor(P,0,Q,F(1,2)),F(3,8))

    def test_end_and_unknown(self):
        self.assertEqual(td(1,G,None,False),1)
        with self.assertRaises(ValueError):
            td(1,G,None,True)

    def test_masks(self):
        self.assertEqual(report()["wrong_timeout"],"-3/16")
        self.assertEqual(report()["wrong_terminal"],"0")

    def test_shared_gradient(self):
        # Perturb a shared scalar w: V=w and pi1=logistic(w), return fixed 2.
        e=1e-5
        def l(w,stop):
            return (2 if stop else 2-w)*math.log1p(math.exp(-w))
        for stop,exact in ((True,-1),(False,-1-math.log(2))):
            self.assertAlmostEqual((l(e,stop)-l(-e,stop))/(2*e),exact,places=8)

    def test_report(self):
        self.assertEqual(report()["targets"],["1","5"])
        self.assertEqual(report()["actor"],"3/4")
        self.assertEqual(report()["critic_next"],"1")


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main()
