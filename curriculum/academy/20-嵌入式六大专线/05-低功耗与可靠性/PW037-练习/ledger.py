"""Synthetic charge budgets only; no battery access or physical operation."""
from dataclasses import dataclass, replace
from fractions import Fraction as F
import unittest

@dataclass(frozen=True)
class Span:
    hours:int
    self_loss_per_day: tuple | None  # uAh/day, non-overlapping boundary
    standby: tuple | None           # uA
    activity: tuple | None          # extra uAh for this span

def estimate(start, spans, threshold):
    def interval(x):
        return (type(x) is tuple and len(x)==2 and
                all(type(z) is int and z>=0 for z in x) and x[0]<=x[1])
    if not interval(start) or type(threshold) is not int or threshold<0:
        raise ValueError("invalid start or reserve")
    for s in spans:
        if type(s.hours) is not int or s.hours<=0 or any(
                x is not None and not interval(x) for x in
                (s.self_loss_per_day,s.standby,s.activity)):
            raise ValueError("invalid span")
    if not spans: return "NO_WINDOW",None
    if any(x is None for s in spans for x in
           (s.self_loss_per_day,s.standby,s.activity)):
        return "UNMEASURED",None
    parts=tuple(sum((fn(s,k) for s in spans),F(0)) for fn in
                (lambda s,k:F(s.hours*s.self_loss_per_day[k],24),
                 lambda s,k:s.hours*s.standby[k],lambda s,k:s.activity[k])
                for k in (0,1))
    losses=(sum(parts[0::2]),sum(parts[1::2]))
    lo,hi=start[0]-losses[1],start[1]-losses[0]
    verdict="PASS" if lo>=threshold else "FAIL" if hi<threshold else "INDETERMINATE"
    return verdict,{"loss_parts":parts,"net":(lo,hi)}

class Cases(unittest.TestCase):
    def test_day_conversion_and_reserve(self):
        s=Span(48,(10,14),(2,3),(5,7))
        want={"loss_parts":(20,28,96,144,5,7),"net":(821,929)}
        self.assertEqual(estimate((1000,1050),[s],821),("PASS",want))
        self.assertEqual(estimate((1000,1050),[s],822),("INDETERMINATE",want))
        self.assertEqual(estimate((1000,1050),[s],930),("FAIL",want))
    def test_missing_and_negative_margin(self):
        s=Span(1,(1,1),(0,0),(0,0))
        self.assertEqual(estimate((0,0),[s],0)[1]["net"],(F(-1,24),F(-1,24)))
        self.assertEqual(estimate((0,0),[replace(s,standby=None)],0),("UNMEASURED",None))
        self.assertEqual(estimate((0,0),[],0),("NO_WINDOW",None))
    def test_malformed(self):
        for s in (Span(0,(0,0),(0,0),(0,0)),Span(True,(0,0),(0,0),(0,0)),
                  Span(1,(2,1),(0,0),(0,0))):
            with self.assertRaises(ValueError): estimate((1,2),[s],0)
if __name__=="__main__":
    unittest.main()
