"""Synthetic five-cell ring localization using exact rational arithmetic."""
from fractions import Fraction as Q
import argparse
import unittest

MAP = (False, True, False, True, False)
MOTION = ((0,Q(1,4)),(1,Q(1,2)),(2,Q(1,4)))
INITIAL = (Q(1),Q(0),Q(0),Q(0),Q(0))


def probabilities(p, n):
    p = tuple(map(Q,p))
    if len(p)!=n or min(p)<0 or sum(p)!=1:
        raise ValueError("invalid normalized probability vector")
    return p


def predict(belief, motion=MOTION):
    b=probabilities(belief,len(MAP))
    probabilities((w for _,w in motion),len(motion))
    out=[Q(0)]*len(b)
    for i, mass in enumerate(b):
        for delta,w in motion:
            out[(i+delta)%len(b)] += mass*w
    return tuple(out)


def update(p, observation, sensor_map=MAP, hit=Q(3,4), false=Q(1,4)):
    p=probabilities(p,len(MAP))
    if len(sensor_map) != len(p) or not (0<=hit<=1 and 0<=false<=1):
        raise ValueError("invalid sensor likelihoods")
    if observation is None:
        return p,None
    if type(observation) is not bool:
        raise ValueError("expected observed positive, observed negative, or missing")
    positive=[hit if marker else false for marker in sensor_map]
    joint=tuple(v*(s if observation else 1-s) for v,s in zip(p,positive))
    evidence=sum(joint)
    if not evidence:
        raise ValueError("observation is impossible under the declared joint model")
    return tuple(v/evidence for v in joint),evidence


class Check(unittest.TestCase):
    def test_step_one_hand_calculation(self):
        p=predict(INITIAL)
        self.assertEqual(p,(Q(1,4),Q(1,2),Q(1,4),0,0))
        self.assertEqual(update(p,True),((Q(1,8),Q(3,4),Q(1,8),0,0),Q(1,2)))
        self.assertEqual(update(p,False),((Q(3,8),Q(1,4),Q(3,8),0,0),Q(1,2)))

    def test_missing_is_no_sensor_update(self):
        p=predict(INITIAL)
        self.assertEqual(update(p,None),(p,None))
        self.assertNotEqual(update(p,False)[0],p)

    def test_heldout_three_steps(self):
        b,_=update(predict(INITIAL),True)
        b,_=update(predict(b),None)
        self.assertEqual(b,tuple(Q(k,32) for k in (1,8,14,8,1)))
        crossed=predict(b)
        self.assertEqual(crossed,tuple(Q(k,128) for k in (11,11,31,44,31)))
        b,z=update(crossed,False)
        self.assertEqual(b,tuple(Q(k,274) for k in (33,11,93,44,93)))
        self.assertEqual(z,Q(137,256))

    def test_ring_wrap_and_mass(self):
        p=predict((0,0,0,0,1))
        self.assertEqual(p,(Q(1,2),Q(1,4),0,0,Q(1,4)))
        self.assertEqual(sum(p),1)

    def test_impossible_is_not_uniform_fallback(self):
        with self.assertRaisesRegex(ValueError,"impossible"):
            update(INITIAL,True,hit=1,false=0)

    def test_bad_contract(self):
        for bad in ((0,0,0,0,0), (1,-1,1,0,0),(1,0,0)):
            with self.assertRaises(ValueError):
                predict(bad)
        for bad in (0,1,"unknown"):
            with self.assertRaises(ValueError):
                update(INITIAL,bad)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    args=p.parse_args()
    if args.test:
        unittest.main(argv=["discrete_bayes.py"],verbosity=2)
    else:
        b=INITIAL
        for label, obs in (("positive",True),("missing",None),("negative",False)):
            a=predict(b)
            b,z=update(a,obs)
            print(label, "pred", list(map(str,a)), "post", list(map(str,b)), "evidence",z)
