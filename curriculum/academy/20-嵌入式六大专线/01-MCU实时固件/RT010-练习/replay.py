from dataclasses import dataclass, replace
from fractions import Fraction as F
import unittest


@dataclass(frozen=True)
class Input:
    version: str = "cycle-v1"
    session: str = "S-A"
    reference: str = "clock-A"
    anchor: int = 14
    period_ms: int = 4
    tick_hz: int = 1000
    modulus: int = 16
    checkpoints: tuple = ((14,14),(16,0),(19,3),(22,6),(25,9),(29,13))
    phase_rows: tuple = ((16,2,0,0,"owner"),(19,1,3,0,"owner"),
                         (22,1,6,0,"guest"),(25,3,9,0,"owner"),
                         (29,3,13,0,"owner"))
    # Row: read tick, install age, observed low, direct observation cost, owner.
    event_ticks: tuple = (18,22,26,30)
    start_ticks: tuple = (19,22,28,31)
    finish_ticks: tuple = (20,23,30,33)
    cut: int = 33
    cost_budget: int = 1


def ordered_snapshot(high1, low, high2):
    if not 0<=low<16 or min(high1,high2)<0:
        raise ValueError("invalid split snapshot")
    return None if high1!=high2 else 16*high1+low


def replay(s):
    if (s.version,s.session,s.reference,s.modulus,s.tick_hz) != (
            "cycle-v1","S-A","clock-A",16,1000):
        return "blocked-context",()
    if F(s.period_ms*s.tick_hz,1000)!=4 or s.anchor!=14 or s.cost_budget!=1:
        return "blocked-profile",()
    if any(not 0 <= low < s.modulus or t%s.modulus!=low for t,low in s.checkpoints):
        return "blocked-snapshot",()
    if not s.checkpoints or s.checkpoints[0][0]!=s.anchor or any(
            not 0 < b[0]-a[0] < s.modulus//2 for a,b in zip(s.checkpoints,s.checkpoints[1:])):
        return "blocked-clock",()
    if len(s.phase_rows)!=5 or any(len(x)!=4 for x in (
            s.event_ticks,s.start_ticks,s.finish_ticks)) or s.cut<0:
        raise ValueError("invalid log shape")
    result=[]
    for k,(read,age,low,direct,owner) in enumerate(s.phase_rows):
        due=s.anchor+4*(k+1)
        if (read,low) not in s.checkpoints or not 0<=age<8 or not -7<=due-read<=7:
            return "blocked-clock",()
        if not 0<=direct<=s.cost_budget:
            return "blocked-budget",()
        if due>=s.cut:
            result.append((k+1,due,"not-due"))
        elif read+age>=s.cut:
            result.append((k+1,due,"install-unobserved"))
        elif read>=due or read+age>due:
            result.append((k+1,due,"crossed"))
        elif read+age==due:
            result.append((k+1,due,"same-tick"))
        elif owner!="owner":
            result.append((k+1,due,"foreign-flag"))
        else:
            if k>=len(s.event_ticks):
                return "blocked-evidence",()
            edge,start,end=s.event_ticks[k],s.start_ticks[k],s.finish_ticks[k]
            if edge!=due or not edge<=start<end:
                return "blocked-evidence",()
            label=("not-yet-dispatched" if start>=s.cut else
                   "in-flight" if end>=s.cut else
                   "met" if end<=due+4 else "late")
            result.append((k+1,due,label))
    return "synthetic",tuple(result)


GOLD=((1,18,"same-tick"),(2,22,"met"),(3,26,"foreign-flag"),
      (4,30,"in-flight"),(5,34,"not-due"))


class Tests(unittest.TestCase):
    def test_full_and_cut(self):
        self.assertEqual(replay(Input()),("synthetic",GOLD))
        self.assertEqual(replay(replace(Input(),cut=32))[1][3],(4,30,"in-flight"))
        self.assertEqual(replay(replace(Input(),cut=21))[1][1],(2,22,"not-due"))

    def test_reject(self):
        s=Input()
        for changed,want in (
                (replace(s,session="S-B"),"blocked-context"),
                (replace(s,period_ms=5),"blocked-profile"),
                (replace(s,checkpoints=((14,14),(30,14))),"blocked-clock"),
                (replace(s,checkpoints=s.checkpoints[:-1]+((29,12),)),"blocked-snapshot"),
                (replace(s,event_ticks=(18,21,26,30)),"blocked-evidence"),
                (replace(s,phase_rows=s.phase_rows[:1]+((19,1,3,2,"owner"),)+s.phase_rows[2:]),
                 "blocked-budget")):
            self.assertEqual(replay(changed),(want,()))

    def test_snapshot_and_crossed(self):
        self.assertIsNone(ordered_snapshot(0,0,1))
        self.assertEqual(ordered_snapshot(1,0,1),16)
        s=Input()
        rows=((16,3,0,0,"owner"),)+s.phase_rows[1:]
        self.assertEqual(replay(replace(s,phase_rows=rows))[1][0],(1,18,"crossed"))
        s=replace(s,cut=34)
        self.assertEqual(replay(s)[1][3],(4,30,"met"))


if __name__=="__main__":
    unittest.main(verbosity=2)
