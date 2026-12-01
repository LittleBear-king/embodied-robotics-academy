"""Synthetic single-cell log-odds with exact integer updates."""
import math
import sys
import unittest


def probability(score):
    e=math.exp(-abs(score))
    return 1/(1+e) if score>=0 else e/(1+e)


def status(score, evidence):
    if not evidence:
        return "unseen"
    if score>=1:
        return "occupied"
    if score<=-1:
        return "free"
    return "undecided"


def replay(events, cap):
    if cap is not None and cap<1:
        raise ValueError("virtual cap must be positive")
    values={"hit":1,"clear":-1,"occluded":0,"missing":0}
    score=evidence=0
    rows=[]
    for e in events:
        step=values[e]
        if step:
            score+=step
            evidence+=1
            if cap is not None:
                score=min(cap,max(-cap,score))
        rows.append((score,evidence,status(score,evidence)))
    return rows


def recovery(cap):
    rows=replay(["hit"]*8+["occluded"]*2+["clear"]*9,cap)
    clearing=rows[10:]
    return (rows[7][0], next((i for i,r in enumerate(clearing,1) if r[2]=="undecided"),None),
            next((i for i,r in enumerate(clearing,1) if r[2]=="free"),None))


class Tests(unittest.TestCase):
    def test_hand_recovery(self):
        self.assertEqual([recovery(n) for n in (2,5,None)],[(2,2,3),(5,5,6),(8,8,9)])

    def test_no_evidence_is_not_clear(self):
        self.assertEqual(replay(("missing","occluded"),2),
                         [(0,0,"unseen"),(0,0,"unseen")])
        self.assertEqual(replay(("hit","missing","occluded"),2),[(1,1,"occupied")]*3)

    def test_zero_score_not_equal_to_never_seen(self):
        self.assertEqual(replay(("hit","clear"),2)[-1],(0,2,"undecided"))

    def test_saturation_order_and_limits(self):
        a=("hit","hit","hit","clear","clear")
        b=("clear","clear","hit","hit","hit")
        self.assertEqual([replay(s,2)[-1][0] for s in (a,b)],[0,1])
        self.assertEqual([replay(s,None)[-1][0] for s in (a,b)],[1,1])
        self.assertEqual(replay(("clear",)*10,2)[-1][0],-2)

    def test_odds_interpretation(self):
        self.assertAlmostEqual(probability(1)/(1-probability(1)),math.e)
        self.assertAlmostEqual(probability(-5)+probability(5),1.0)
        self.assertEqual(probability(-1000),0.0)


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for limit in (2,5,None):
            print(limit,"posthit/first-undecided/first-free",recovery(limit))
    else:
        raise SystemExit("usage: logodds.py [--test]")
