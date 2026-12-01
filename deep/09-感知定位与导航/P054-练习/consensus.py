"""Synthetic vertical-distance line RANSAC. No dependencies or devices."""
import random
import sys
import unittest
from fractions import Fraction as F
from math import comb

TRUE = (F(2), F(1))
RIVAL = (F(-1), F(40))


def points(kind):
    if kind == "isolated":
        return [(x, 2*x+1) for x in range(12)] + [
            (x, y) for x,y in enumerate((90,-34,7,62,-50,22,47,-30))]
    if kind == "coherent":
        return [(x, 2*x+1) for x in range(7)] + [(x, 40-x) for x in range(13)]
    if kind == "curved":
        return [(x, x*x+1) for x in range(-10,10)]
    raise ValueError(kind)


def model(p,q):
    x,y = p
    a,b = q
    if a == x:
        return None
    m=F(b-y,a-x)
    return m,F(y)-m*x


def support(data, line, tol=F(1,4)):
    a,b=line
    errors=[abs(y-(a*x+b)) for x,y in data]
    return tuple(i for i,e in enumerate(errors) if e<=tol),errors


def run(data, budget, seed):
    if len(data)<2 or budget<1:
        return None, (), 0
    rng=random.Random(seed)
    fallback=(None, (), 0)
    score=None
    tried=0
    for _ in range(budget):
        i,j=rng.sample(range(len(data)),2)
        line=model(data[i],data[j])
        if line is None:
            continue
        tried+=1
        chosen,errors=support(data,line)
        key=(len(chosen),-sum(errors[i] for i in chosen))
        if score is None or key>score:
            score=key
            fallback=(line,chosen)
    return (*fallback[:2],tried)


def hit_probability(n,k,s,budget):
    if not (1<=s<=n and 0<=k<=n and budget>=0):
        raise ValueError("invalid sampling design")
    one=F(comb(k,s),comb(n,s))
    return 1-(1-one)**budget


class Tests(unittest.TestCase):
    def test_hand_and_degenerate(self):
        self.assertEqual(model((0,1),(3,7)),TRUE)
        self.assertIsNone(model((2,0),(2,1)))
        self.assertEqual(run([(2,0),(2,1)],5,4),(None,(),0))

    def test_clean_subset_and_budget(self):
        p=points("isolated")
        self.assertNotEqual(run(p,1,1)[0],TRUE)
        self.assertEqual(run(p,32,1)[:2],(TRUE,tuple(range(12))))
        self.assertEqual(run(p,32,1),run(p,32,1))

    def test_wrong_majority(self):
        m,chosen,_=run(points("coherent"),64,2)
        self.assertEqual((m,len(chosen)),(RIVAL,13))
        _,e=support([(-2,-3),(-3,-5)],m)
        self.assertTrue(all(x>40 for x in e))

    def test_no_globally_valid_line_in_curved_fixture(self):
        self.assertLessEqual(len(run(points("curved"),64,2)[1]),2)

    def test_probability(self):
        self.assertEqual(hit_probability(4,2,2,1),F(1,6))
        self.assertEqual(hit_probability(4,2,2,2),F(11,36))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for k in ("isolated","coherent","curved"):
            p=points(k)
            for budget in (1,8,64):
                h,i,tried=run(p,budget,1)
                print(k,budget,h,f"{len(i)}/{len(p)}",f"valid_trials={tried}")
    else:
        raise SystemExit("usage: consensus.py [--test]")
