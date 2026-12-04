"""Frozen in-memory differential coverage demonstration; no network or files."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
from math import comb, log, sqrt
import json
import sys
import unittest


@dataclass(frozen=True)
class Pair:
    key: str
    eligible: int
    baseline_on: int
    candidate_on: int
    baseline_unknown: int = 0
    candidate_unknown: int = 0


def validate(pairs):
    if not pairs:
        raise ValueError("no windows")
    seen = set()
    for p in pairs:
        counts = (p.eligible, p.baseline_on, p.candidate_on, p.baseline_unknown, p.candidate_unknown)
        if (type(p.key) is not str or not p.key or p.key in seen or
            any(type(v) is not int or v < 0 for v in counts) or not p.eligible or
            p.baseline_on + p.baseline_unknown > p.eligible or
            p.candidate_on + p.candidate_unknown > p.eligible):
            raise ValueError("invalid window")
        seen.add(p.key)


def bounds(pairs):
    validate(pairs)
    lows = [Q(p.candidate_on - p.baseline_on - p.baseline_unknown, p.eligible) for p in pairs]
    highs = [Q(p.candidate_on + p.candidate_unknown - p.baseline_on, p.eligible) for p in pairs]
    return sum(lows) / len(pairs), sum(highs) / len(pairs)


def window_mean_and_request_weighted(pairs):
    lo, hi = bounds(pairs)
    if lo != hi:
        raise ValueError("unknown statuses prevent point result")
    return lo, Q(sum(p.candidate_on-p.baseline_on for p in pairs), sum(p.eligible for p in pairs))


def exact_sign(pairs):
    validate(pairs)
    if any(p.baseline_unknown or p.candidate_unknown for p in pairs):
        raise ValueError("exact sign demonstration requires complete statuses")
    positive = sum(p.candidate_on > p.baseline_on for p in pairs)
    negative = sum(p.candidate_on < p.baseline_on for p in pairs)
    n = positive+negative
    return positive, negative, len(pairs)-n, min(1,Q(2*sum(comb(n,i) for i in range(min(positive,negative)+1)),2**n))


def hoeffding_envelope(lo, hi, n, alpha):
    if type(n) is not int or n < 1 or not -1 <= lo <= hi <= 1 or not 0 < alpha < 1:
        raise ValueError("invalid interval contract")
    radius=sqrt(2*log(2/alpha)/n)
    return radius,max(-1.0,float(lo)-radius),min(1.0,float(hi)+radius)


BASELINE=(3,3,2,5,2,4,4,3)
CANDIDATE=(5,4,2,4,4,5,2,4)
PAIRS=tuple(Pair(str(i),6,a,b) for i,(a,b) in enumerate(zip(BASELINE,CANDIDATE),1))
INCOMPLETE=(replace(PAIRS[0],baseline_unknown=1),replace(PAIRS[1],candidate_unknown=1),*PAIRS[2:])
MIX=(Pair("small",2,0,2),Pair("large",10,8,5))


def report():
    lo,hi=bounds(PAIRS)
    u,v=bounds(INCOMPLETE)
    plus,minus,tied,p=exact_sign(PAIRS)
    radius,l,h=hoeffding_envelope(lo,hi,8,0.05)
    return {"observed_delta":str(lo),"unknown_completion_delta":[str(u),str(v)],
            "assumption_conditional_hoeffding_95": [round(l,6),round(h,6)],
            "radius":round(radius,6),"signs":[plus,minus,tied],"sign_null_two_sided_p": str(p),
            "unequal_window_estimands": [str(x) for x in window_mean_and_request_weighted(MIX)]}


class Tests(unittest.TestCase):
    def test_fixed(self):
        self.assertEqual(window_mean_and_request_weighted(PAIRS),(Q(1,12),Q(1,12)))
        self.assertEqual(bounds(INCOMPLETE),(Q(1,16),Q(5,48)))
        self.assertEqual(exact_sign(PAIRS),(5,2,1,Q(29,64)))
        self.assertEqual(window_mean_and_request_weighted(MIX),(Q(7,20),-Q(1,12)))
        self.assertEqual(report()["assumption_conditional_hoeffding_95"],[-0.876989,1.0])

    def test_completion_oracle(self):
        valid=[(k,u) for k in range(3) for u in range(3-k)]
        for (a,u),(b,v),(c,w),(d,x) in product(valid,repeat=4):
            pairs=(Pair("1",2,a,b,u,v),Pair("2",2,c,d,w,x))
            actual=[]
            for counts in product(*(range(q+1) for q in (u,v,w,x))):
                i,j,k,l=counts
                actual.append(Q(b+j-a-i+d+l-c-k,4))
            self.assertEqual(bounds(pairs),(min(actual),max(actual)))

    def test_sign_against_enumeration(self):
        for n in range(9):
            for k in range(n+1):
                obs = abs(2*k-n)
                ref=Q(sum(abs(sum(vec)) >= obs for vec in product((-1,1),repeat=n)),2**n)
                pairs=tuple(Pair(str(i),1,int(i>=k),int(i<k)) for i in range(n))+(Pair("tie",1,1,1),)
                self.assertEqual(exact_sign(pairs)[-1], ref)

    def test_invalid_and_invariance(self):
        for x in ((),(PAIRS[0],PAIRS[0]),(Pair("z",1,1,0,1),),(Pair("z",True,0,0),)):
            with self.assertRaises(ValueError):
                bounds(x)
        with self.assertRaises(ValueError):
            exact_sign(INCOMPLETE)
        self.assertEqual(bounds(INCOMPLETE[::-1]),bounds(INCOMPLETE))
        self.assertEqual(exact_sign(PAIRS[::-1]),exact_sign(PAIRS))
        self.assertGreater(hoeffding_envelope(0,0,8,.05)[0],hoeffding_envelope(0,0,16,.05)[0])
        with self.assertRaises(ValueError):
            hoeffding_envelope(0,0,8,1.0)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
