"""Exact finite paper posterior, no simulator or robot."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import product, permutations
import json
import sys
import unittest


def normalize(weights):
    if not weights or any(w < 0 for w in weights.values()) or not sum(weights.values()):
        raise ValueError("no normalizable mass")
    total=sum(weights.values())
    return {p:F(w)/total for p,w in sorted(weights.items()) if w}


def update(prior, likelihood):
    if (prior.keys()!=likelihood.keys() or not prior
            or any(w<0 for w in prior.values())
            or any(not 0<=w<=1 for w in likelihood.values())):
        raise ValueError("invalid prior or likelihood contract")
    return normalize({p:prior[p]*likelihood[p] for p in prior})


def independent_joint(joint):
    left,right=defaultdict(F),defaultdict(F)
    for (d,b),w in joint.items():
        left[d]+=w
        right[b]+=w
    return {(d,b):left[d]*right[b] for d,b in product(sorted(left),sorted(right))}


def prediction(joint,slope):
    values=defaultdict(F)
    for (d,b),w in joint.items():
        values[b-slope*d]+=w
    return dict(sorted(values.items()))


def event(values,threshold):
    return sum((w for y,w in values.items() if y>=threshold),F(0))


def event_with_noise(values,threshold,noise):
    return sum((w*v for (y,w),(e,v) in product(values.items(),noise.items())
                if y+e>=threshold),F(0))


def distance(a,b):
    return sum((abs(a.get(k,0)-b.get(k,0)) for k in a.keys()|b.keys()),F(0))/2


PRIOR={(d,b): (2 if d==1 else 1) for d,b in product(range(3),(1,3,5))}
LIKE={(d,b): F(b-2*d==1) for d,b in PRIOR}
POST=update(PRIOR,LIKE)
IND=independent_joint(POST)
POINT={(1,3):F(1)}


class Tests(unittest.TestCase):
    def test_update(self):
        self.assertEqual(POST,{(0,1):F(1,4),(1,3):F(1,2),(2,5):F(1,4)})
        self.assertEqual(update({(0,1):3,(1,3):1},{(0,1):F(1,3),(1,3):F(1)}),
                         {(0,1):F(1,2),(1,3):F(1,2)})

    def test_margins(self):
        for axis in range(2):
            for v in {k[axis] for k in POST}:
                self.assertEqual(sum(w for k,w in POST.items() if k[axis]==v),
                                 sum(w for k,w in IND.items() if k[axis]==v))
        self.assertEqual((sum(IND[k] for k in POST),distance(POST,IND)),(F(3,8),F(5,8)))

    def test_predict(self):
        self.assertEqual(prediction(POST,2),{1:F(1)})
        self.assertEqual(prediction(POST,-2),{1:F(1,4),5:F(1,2),9:F(1,4)})
        self.assertEqual([event(prediction(p,-2),8) for p in (POST,IND,POINT)],
                         [F(1,4),F(1,16),F(0)])
        self.assertEqual([event(prediction(p,2),2) for p in (POST,IND,POINT)],
                         [F(0),F(5,16),F(0)])
        self.assertEqual(event_with_noise(prediction(POST,-2),9,{-1:F(1,2),1:F(1,2)}),F(1,8))

    def test_invalid(self):
        for prior,like in (({},{}),({(0,1):1},{}),
                           ({(0,1):1},{(0,1):0}),
                           ({(0,1):-1},{(0,1):1}),
                           ({(0,1):1},{(0,1):2})):
            with self.assertRaises(ValueError):
                update(prior,like)

    def test_input_permutation(self):
        for entries in permutations(POST.items()):
            self.assertEqual(prediction(dict(entries),-2),prediction(POST,-2))

    def test_ticket_oracle(self):
        for masses in product(range(1,4),repeat=3):
            j=normalize(dict(zip(POST,masses)))
            tickets=[k for k,n in zip(POST,masses) for _ in range(n)]
            for slope,cut in product(range(-3,4),range(-2,13)):
                n=sum(b-slope*d>=cut for d,b in tickets)
                m=sum(b-slope*d>=cut for (d,_),(_,b) in product(tickets,repeat=2))
                self.assertEqual(event(prediction(j,slope),cut),F(n,len(tickets)))
                self.assertEqual(event(prediction(independent_joint(j),slope),cut),
                                 F(m,len(tickets)**2))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-posterior-v1", "units":{"d":"tick=10ms","b":"degree"},
          "posterior":[[d,b,str(w)] for (d,b),w in POST.items()],
          "invented_joint_mass":str(distance(POST,IND)),
          "events":[[str(event(prediction(p,2),2)),str(event(prediction(p,-2),8))]
                    for p in (POST,IND,POINT)]},sort_keys=True))
    else:
        unittest.main()
