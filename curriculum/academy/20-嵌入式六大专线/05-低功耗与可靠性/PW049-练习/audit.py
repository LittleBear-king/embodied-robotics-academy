from dataclasses import dataclass, replace
from fractions import Fraction as F
from collections import defaultdict
import unittest


@dataclass(frozen=True)
class Slot:
    run: str
    reset: str
    stratum: str
    variant: str


@dataclass(frozen=True)
class Capture:
    slot: Slot
    protocol: str
    anchor: str
    intervals: tuple = ()
    issue: str = ""


def audit(plan, captures, *, protocol, anchor, window):
    start, end = map(F, window)
    if not protocol or not anchor or start >= end:
        raise ValueError("invalid frozen protocol")
    if not plan or any(not all((s.run, s.reset, s.stratum, s.variant)) for s in plan):
        raise ValueError("invalid plan")
    if len({s.run for s in plan}) != len(plan) or len({s.reset for s in plan}) != len(plan):
        raise ValueError("duplicate run or reset in plan")
    lookup = {s.run: s for s in plan}
    by_id = {}
    for cap in captures:
        key = cap.slot.run
        if key not in lookup or key in by_id:
            raise ValueError("unplanned or duplicate capture")
        by_id[key] = cap

    ledger = []
    groups = defaultdict(list)
    for s in plan:
        cap = by_id.get(s.run)
        reason, mean = "", None
        if cap is None:
            reason = "missing"
        elif (cap.slot != s or cap.protocol != protocol or cap.anchor != anchor):
            reason = "metadata-mismatch"
        elif cap.issue:
            reason = cap.issue
        else:
            cursor, total = start, F(0)
            for left, right, value in cap.intervals:
                a, b, value = map(F, (left, right, value))
                if a != cursor or not a < b <= end:
                    reason = "coverage"
                    break
                total += (b-a)*value
                cursor = b
            if not reason and cursor != end:
                reason = "coverage"
            if not reason:
                mean = total/(end-start)
                groups[(s.stratum,s.variant)].append(mean)
        ledger.append((s.run, reason or "valid", mean))
    stats = {key: (len(v), sum(v)/len(v)) for key,v in groups.items()}
    return ledger, stats


PLAN = [Slot("a", "1", "cool", "A"), Slot("b", "2", "cool", "A"),
        Slot("c", "3", "cool", "B"), Slot("d", "4", "warm", "A"),
        Slot("e", "5", "warm", "B"), Slot("f", "6", "warm", "B"),
        Slot("g", "7", "warm", "A"), Slot("h", "8", "cool", "B")]


def cap(idx, intervals=(), issue=""):
    return Capture(PLAN[idx], "p1", "ready", tuple(intervals), issue)


DATA = [cap(0, [(2,3,1),(3,5,7)]), cap(1, [(2,5,9)]), cap(2, [(2,5,8)]),
        cap(3, [(2,5,20)]), cap(4, [(2,5,24)]),
        cap(5, [(2,3,24),(4,5,24)]), cap(6, issue="aborted")]


class Tests(unittest.TestCase):
    def run_audit(self, data, plan=PLAN):
        return audit(plan, data, protocol="p1", anchor="ready", window=(2,5))

    def test_stats_and_ledger(self):
        ledger, stats = self.run_audit(DATA)
        self.assertEqual(ledger, [("a","valid",5),("b","valid",9),("c","valid",8),
                                  ("d","valid",20),("e","valid",24),("f","coverage",None),
                                  ("g","aborted",None),("h","missing",None)])
        self.assertEqual(stats,{("cool","A"):(2,7),("cool","B"):(1,8),
                                ("warm","A"):(1,20),("warm","B"):(1,24)})

    def test_split_and_freeze(self):
        data = [replace(DATA[0],intervals=((2,3,1),(3,4,7),(4,5,7))),*DATA[1:]]
        self.assertEqual(self.run_audit(data),self.run_audit(DATA))
        for changed in (replace(DATA[0], protocol="p2"), replace(DATA[0],anchor="trigger"),
                        replace(DATA[0],slot=replace(PLAN[0], stratum="warm"))):
            self.assertEqual(self.run_audit([changed,*DATA[1:]])[0][0],
                             ("a","metadata-mismatch",None))
        self.assertEqual(self.run_audit([cap(0, [(3,6,5)]),*DATA[1:]])[0][0],
                         ("a","coverage",None))

    def test_identity(self):
        for data in (DATA+[DATA[0]],DATA+[replace(DATA[0],slot=replace(PLAN[0],run="x"))]):
            with self.assertRaises(ValueError):
                self.run_audit(data)
        with self.assertRaises(ValueError):
            self.run_audit(DATA,[PLAN[0],replace(PLAN[1],reset=PLAN[0].reset),*PLAN[2:]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
