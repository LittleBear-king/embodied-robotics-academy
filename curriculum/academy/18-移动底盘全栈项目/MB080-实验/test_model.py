from pathlib import Path
from itertools import product
import unittest
import json

from model import play,report

CASES=json.loads(Path(__file__).with_name("cases.json").read_text())


def oracle(case):
    local=[(i,row) for i,row in enumerate(case["cards"])
           if tuple(row[1:3])==(case["task"],case["epoch"])]
    first=[(i,c) for i,c in local if not any(j<i and a[3]==c[3] for j,a in local)]
    live=[(i,c) for i,c in first if c[0]<case["d"]]
    inf=len(case["cards"])+1
    A=next((i for i,c in live if c[4]=="A" and all(q in c[5]
             for q in ("position","identity"))),inf)
    B=next((i for i,c in live if i>A and c[4]=="B" and all(q in c[5]
             for q in ("position","heading","sweep"))),inf)
    cancel,root=next(((i,c[3]) for i,c in live if c[4]=="cancel"),(inf,None))
    if B<cancel:
        return "delivered",None,True
    if cancel<inf:
        done=any(i>cancel and c[4]=="confirm" and c[5]==root for i,c in first)
        return ("canceled" if done else "canceling"),root,A<cancel
    return ("timed out" if case["H"]>=case["d"] else "await B" if A<inf else "await A"),None,A<inf


class Paper(unittest.TestCase):
    def test_cases(self):
        r=report(CASES)
        self.assertEqual(r["total"],7)
        self.assertEqual(r["counts"],{"delivered":1,"timed out":2,
                       "canceled":1,"canceling":1,"await B":2})
        self.assertEqual([x["decision"] for x in r["cases"]["ordering"]["log"]],
                         ["wrong station order","missing station evidence","conflict","accepted A"])
        self.assertEqual([x["decision"] for x in r["cases"]["edge"]["log"]],
                         ["accepted A","deadline","inactive for event"])
        self.assertFalse(play(dict(CASES[-1],cards=[]))["accepted_A"])

    def test_order_on_equal_time(self):
        A=[0,"R","E","a","A",["position","identity"]]
        B=[1,"R","E","b","B",["position","heading","sweep"]]
        C=[1,"R","E","c","cancel",None]
        base=dict(task="R",epoch="E",d=5,H=4)
        self.assertEqual(play(dict(base,cards=[A,B,C]))["final"],"delivered")
        self.assertEqual(play(dict(base,cards=[A,C,B]))["final"],"canceling")
        with self.assertRaises(ValueError):
            play(dict(base,cards=[B,A]))

    def test_independent_positions(self):
        samples=[("a","A",["position","identity"]),("a","A",["position"]),
                 ("b","B",["position","heading","sweep"]),("b","B",[]),
                 ("c","cancel",None),("d","cancel",None),
                 ("z","confirm","c"),("q","confirm","d")]
        n=0
        for seq,cutoff in product(product(samples,repeat=4),(2,4)):
            for k in range(1,5):
                cards=[[t,"R","E",*row] for t,row in enumerate(seq[:k])]
                c=dict(task="R",epoch="E",d=cutoff,H=k-1,cards=cards)
                r=play(c)
                self.assertEqual((r["final"],r["cancel_root"],r["accepted_A"]),oracle(c))
                n+=1
        self.assertEqual(n,32768)
