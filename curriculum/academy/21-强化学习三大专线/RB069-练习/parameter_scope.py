"""Exact offline paper distributions: no RNG, environment, or robot."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import product
from math import comb
import json
import sys
import unittest


def table(scope,n,p=F(1,2)):
    if type(n) is not int or not 1<=n<=10 or not 0<=p<=1:
        raise ValueError("invalid paper scope contract")
    if scope=="nominal":
        if p!=F(1,2):
            raise ValueError("nominal didactic value is fixed")
        return {(1,)*n:F(1)}
    if scope=="episode":
        weights={(0,)*n:1-p,(2,)*n:p}
    elif scope=="step":
        weights={xs:p**xs.count(2)*(1-p)**xs.count(0) for xs in product((0,2),repeat=n)}
    elif scope=="alternate":
        if p!=F(1,2):
            raise ValueError("alternate is symmetric only")
        cycles=[tuple(2*((i+phase)%2) for i in range(n)) for phase in range(2)]
        weights=dict.fromkeys(cycles,F(1,2))
    else:
        raise ValueError("unknown randomization lifetime")
    return {k:F(v) for k,v in weights.items() if v}


def summarise(rows,goal,stall):
    if not rows or sum(rows.values())!=1 or any(w<=0 for w in rows.values()):
        raise ValueError("not a positive normalized table")
    n=len(next(iter(rows)))
    if n<1 or any(len(x)!=n or any(i not in (0,1,2) for i in x) for x in rows):
        raise ValueError("invalid trajectory")
    if not 1<=stall<=n:
        raise ValueError("invalid contiguous stall length")
    sums=defaultdict(F)
    joint=F(0); stalled=F(0)
    for xs,w in rows.items():
        y=sum(xs)
        sums[y]+=w
        hit=any(not any(xs[i:i+stall]) for i in range(n-stall+1))
        if hit:
            stalled+=w
            if y>=goal:
                joint+=w
    avg=sum(y*w for y,w in sums.items())
    return {"mean":avg,"var":sum((y-avg)**2*w for y,w in sums.items()),
            "goal":sum((w for y,w in sums.items() if y>=goal),F(0)),
            "stall":stalled,"goal_and_stall":joint,
            "marginal_means":[sum((x[i]*w for x,w in rows.items()),F(0)) for i in range(n)],
            "totals":dict(sorted(sums.items()))}


KINDS=("nominal","episode","step","alternate")


class Tests(unittest.TestCase):
    def test_examples(self):
        r=[summarise(table(k,4),6,3) for k in KINDS]
        self.assertEqual([(x["mean"],x["var"],x["goal"],x["stall"]) for x in r],
                         [(4,0,0,0),(4,16,F(1,2),F(1,2)),
                          (4,4,F(5,16),F(3,16)),(4,0,0,0)])
        self.assertEqual([x["goal_and_stall"] for x in r],[0]*4)

    def test_matching_marginals(self):
        for k in KINDS[1:]:
            rows=table(k,4)
            for i in range(4):
                self.assertEqual(sum(w for x,w in rows.items() if x[i]==2),F(1,2))
        self.assertEqual(summarise(table("alternate",4),6,3)["totals"],{4:F(1)})

    def test_invalid(self):
        for args in (("invented",4),("step",0),("step",11),("step",4,F(11,10)),
                     ("alternate",4,F(1,4)),("nominal",4,F(1,4))):
            with self.assertRaises(ValueError):
                table(*args)
        for bad in ({},{(0,1):F(1,2)},{(0,):F(1,2),(1,2):F(1,2)}):
            with self.assertRaises(ValueError):
                summarise(bad,6,1)

    def test_closed_form(self):
        for n,p in product(range(1,8),map(F,("0","1/4","1/2","3/4","1"))):
            a=summarise(table("episode",n,p),2,1)
            b=summarise(table("step",n,p),2,1)
            want={2*k:comb(n,k)*p**k*(1-p)**(n-k) for k in range(n+1)}
            self.assertEqual(b["totals"],{k:v for k,v in want.items() if v})
            self.assertEqual((a["var"],b["var"]),(4*n*n*p*(1-p),4*n*p*(1-p)))

    def test_stall_oracle(self):
        for n in range(1,8):
            for r in range(1,n+1):
                states=[1]+[0]*(r-1)
                for _ in range(n):
                    states=[sum(states)]+states[:-1]
                want=1-F(sum(states),2**n)
                self.assertEqual(summarise(table("step",n),3,r)["stall"],want)

    def test_nonjoint_example(self):
        x=summarise(table("step",4),6,3)
        self.assertGreater(x["goal"]*x["stall"],0)
        self.assertEqual(x["goal_and_stall"],0)


if __name__=="__main__":
    if sys.argv[1:]==["report"]:
        print(json.dumps({"contract":"paper-scope-v1","increment_unit":"mm",
                          "tick_ms":10,"goal_mm":6,"stall_ticks":3,
                          "scopes":{k:summarise(table(k,4),6,3) for k in KINDS}},
                         default=str,sort_keys=True))
    else:
        unittest.main()
