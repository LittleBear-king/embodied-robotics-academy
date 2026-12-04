"""Exact finite synthetic scores; no simulation, population fitting or training."""
from fractions import Fraction as F
from itertools import product, permutations
import json
import sys
import unittest


SCORES={"nominal":(6,4),"shifted":(0,4)}
PROPOSAL={"nominal":F(4,5),"shifted":F(1,5)}
TARGET={"nominal":F(1,2),"shifted":F(1,2)}
GAP={"nominal":F(2,5),"shifted":F(2,5),"unseen":F(1,5)}


def check(mass):
    if not mass or sum(mass.values())!=1 or any(w<0 for w in mass.values()):
        raise ValueError("invalid probability mass")


def audit(proposal,target,scores):
    check(proposal)
    check(target)
    for pair in scores.values():
        if len(pair)!=2 or any(x is not None and (type(x) is not int or not 0<=x<=10) for x in pair):
            raise ValueError("bad score interval")
    unsupported=[]; unobserved=[]
    sums=[F(0),F(0),F(0)]
    lows=[F(0),F(0),F(0)]; highs=lows.copy()
    used=F(0)
    for name,w in sorted(target.items()):
        if not w:
            continue
        a,b=scores.get(name,(None,None))
        if not proposal.get(name,0):
            unsupported.append(name)
            a=b=None  # A report about a proposal-sampled comparison only.
        elif a is None or b is None:
            unobserved.append(name)
        if a is not None and b is not None:
            used+=w
            for i,v in enumerate((a,b,b-a)):
                sums[i]+=w*v
        al,ah=(0,10) if a is None else (a,a)
        bl,bh=(0,10) if b is None else (b,b)
        for i,(lo,hi) in enumerate(((al,ah),(bl,bh),(bl-ah,bh-al))):
            lows[i]+=w*lo
            highs[i]+=w*hi
    return {"unsupported":unsupported,"unobserved":unobserved,"paired_mass":used,
            "paired_condition":[s/used for s in sums] if used else None,
            "full_point":sums if used==1 else None,
            "bounds":list(zip(lows,highs))}


def importance(proposal,target,scores):
    info=audit(proposal,target,scores)
    if info["paired_mass"]!=1:
        raise ValueError("target not supported by complete source rows")
    return [sum(w * target.get(k,0)/w * scores[k][i]
                for k,w in proposal.items() if w and target.get(k,0)) for i in range(2)]


class Tests(unittest.TestCase):
    def test_rank_flip(self):
        self.assertEqual(audit(PROPOSAL,PROPOSAL,SCORES)["full_point"],[F(24,5),4,F(-4,5)])
        self.assertEqual(audit(PROPOSAL,TARGET,SCORES)["full_point"],[3,4,1])
        self.assertEqual(importance(PROPOSAL,TARGET,SCORES),[3,4])

    def test_support_gap(self):
        x=audit(PROPOSAL,GAP,SCORES)
        self.assertEqual((x["unsupported"],x["paired_mass"],x["full_point"]),(["unseen"],F(4,5),None))
        self.assertEqual(x["bounds"],[(F(12,5),F(22,5)),(F(16,5),F(26,5)),(F(-6,5),F(14,5))])
        with self.assertRaises(ValueError):
            importance(PROPOSAL,GAP,SCORES)

    def test_missing_not_gap(self):
        s={"nominal":(6,4),"shifted":(None,4)}
        x=audit(PROPOSAL,TARGET,s)
        self.assertEqual((x["unsupported"],x["unobserved"],x["paired_mass"]),
                         ([],["shifted"],F(1,2)))
        self.assertEqual(x["bounds"][1],(4,4))

    def test_validation(self):
        for p,t,s in (({"nominal":F(1,3)},TARGET,SCORES),
                      (PROPOSAL,{"nominal":2,"shifted":-1},SCORES),
                      (PROPOSAL,TARGET,{"nominal":(11,4)})):
            with self.assertRaises(ValueError):
                audit(p,t,s)
        self.assertEqual(audit(PROPOSAL,{"unseen":1},{})["paired_condition"],None)

    def test_order(self):
        for seq in permutations(GAP.items()):
            self.assertEqual(audit(PROPOSAL,dict(seq),SCORES),audit(PROPOSAL,GAP,SCORES))

    def test_completion_oracle(self):
        for n in range(1,8):
            q=F(n,8)
            t={"nominal":(1-q)/2,"shifted":(1-q)/2,"unseen":q}
            r=audit(PROPOSAL,t,SCORES)
            delta=[(1-q)+q*(b-a) for a,b in product(range(11),repeat=2)]
            self.assertEqual(r["bounds"][2],(min(delta),max(delta)))


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-domain-v1","unit":"paper score",
            "proposal":audit(PROPOSAL,PROPOSAL,SCORES),
            "target":audit(PROPOSAL,TARGET,SCORES),
            "gap":audit(PROPOSAL,GAP,SCORES)},default=str,sort_keys=True))
    else:
        unittest.main()
