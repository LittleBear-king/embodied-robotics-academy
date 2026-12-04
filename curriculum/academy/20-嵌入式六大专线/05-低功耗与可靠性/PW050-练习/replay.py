from dataclasses import dataclass, replace
from fractions import Fraction as F
import unittest


@dataclass(frozen=True)
class Run:
    evidence: str
    protocol: str
    boundary: str
    clock: str
    units: tuple
    events: tuple
    blocks: tuple


EVENTS = (("request",0),("ready",1),("working",3),("stop",5),("closed",6))
GOLD = (("startup", 2, 0), ("wait", 4, 0), ("work", 12, 0), ("stop", 0, 3))
GOOD = Run("synthetic","p1","port-A-in","clock-A",("ms","V","mA"),EVENTS,
           ((0,1,2,1),(1,3,4,"1/2"),(3,5,6,1),(5,6,3,-1)))


def verdict(run, *, limit=None):
    if (run.evidence,run.protocol,run.boundary,run.clock,run.units) != (
        "synthetic","p1","port-A-in","clock-A",("ms","V","mA")
    ):
        return "blocked", "provenance-or-units"
    if run.events != EVENTS:
        return "blocked", "event-timeline"
    if limit is None:
        return "blocked", "missing-rule"
    start,end=EVENTS[0][1],EVENTS[-1][1]
    cursor=F(start)
    energies=[[F(0),F(0)] for _ in GOLD]
    for a,b,v,i in run.blocks:
        if any(x is None for x in (a,b,v,i)):
            return "blocked", "unknown"
        a,b,v,i=map(F,(a,b,v,i))
        if a != cursor or not a < b <= end:
            return "blocked", "coverage"
        for n, (_,left) in enumerate(EVENTS[:-1]):
            right=EVENTS[n+1][1]
            dt=max(F(0),min(right,b)-max(left,a))
            e=dt*v*i
            energies[n][int(e<0)] += abs(e)
        cursor=b
    if cursor != end:
        return "blocked", "coverage"
    ledger=tuple((g[0],p,n) for g,(p,n) in zip(GOLD,energies))
    if ledger != GOLD:
        return "blocked", ("gold-mismatch",ledger)
    positive=sum(r[1] for r in ledger)
    negative=sum(r[2] for r in ledger)
    net=positive-negative
    status="synthetic-within" if net<=F(limit) else "synthetic-over"
    return status,(ledger,positive,negative,net,net/(end-start))


class Tests(unittest.TestCase):
    def test_baseline_and_limits(self):
        self.assertEqual(verdict(GOOD,limit=15), ("synthetic-within",(GOLD,18,3,15,F(5,2))))
        self.assertEqual(verdict(GOOD,limit=14)[0],"synthetic-over")
        self.assertEqual(verdict(GOOD),("blocked","missing-rule"))

    def test_blocks(self):
        for blocks,reason in ((GOOD.blocks[:-1],"coverage"),
                              (GOOD.blocks[:2]+((3,5,6,None),)+GOOD.blocks[3:],"unknown"),
                              (GOOD.blocks[1:],"coverage"),
                              (GOOD.blocks[:1]+((0,3,4,"1/2"),)+GOOD.blocks[2:],"coverage")):
            self.assertEqual(verdict(replace(GOOD,blocks=blocks),limit=15),("blocked",reason))
        b=((0,1,2,1),(1,2,4,"1/2"),(2,3,4,"1/2"),*GOOD.blocks[2:])
        self.assertEqual(verdict(replace(GOOD,blocks=b),limit=15),verdict(GOOD,limit=15))
        b=((0,3,2,1),*GOOD.blocks[2:])
        self.assertEqual(verdict(replace(GOOD,blocks=b),limit=15),verdict(GOOD,limit=15))

    def test_context_and_golden(self):
        for changed in (replace(GOOD,evidence="real"),replace(GOOD,protocol="p2"),
                        replace(GOOD,units=("s","V","mA")),replace(GOOD,boundary="port-B")):
            self.assertEqual(verdict(changed,limit=15),("blocked","provenance-or-units"))
        self.assertEqual(verdict(replace(GOOD,events=EVENTS[:-1]),limit=15),
                         ("blocked","event-timeline"))
        changed=replace(GOOD,blocks=((0,1,2,0),(1,3,4,"3/4"),*GOOD.blocks[2:]))
        status,payload=verdict(changed,limit=15)
        self.assertEqual((status,payload[0]),("blocked","gold-mismatch"))
        self.assertEqual(sum(p-n for _,p,n in payload[1]),15)


if __name__ == "__main__":
    unittest.main(verbosity=2)
