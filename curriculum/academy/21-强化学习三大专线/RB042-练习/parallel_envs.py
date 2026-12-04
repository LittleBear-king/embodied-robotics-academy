"""Deterministic vector-round ledger. No processes, devices, or simulators."""
from dataclasses import dataclass, replace
from itertools import permutations, product
import json
import sys
import unittest


@dataclass(frozen=True)
class Ticket:
    lane: str
    epoch: int
    seq: int
    action: int


@dataclass(frozen=True)
class Result:
    ticket: Ticket
    arrival_ms: int
    end_mm: int
    terminal: bool = False
    reset_mm: int | None = None


A = Ticket("A", 4, 0, 1)
B = Ticket("B", 8, 0, -1)
OLD = replace(B, epoch=7)
RA = Result(A, 8, 12, True, -6)
RB = Result(B, 10, -3)
RO = Result(OLD, 4, 30)
PLAN = (A, B)


def seal(plan, receipts, deadline_ms):
    held = {}
    ignored = []
    claimed = {t: [] for t in plan}
    if len({t.lane for t in plan}) != len(plan):
        raise ValueError("one planned ticket per lane")
    for r in receipts:
        if r.ticket not in claimed:
            ignored.append((r.ticket.lane, r.ticket.epoch, "wrong_ticket"))
        elif r.arrival_ms > deadline_ms:
            ignored.append((r.ticket.lane, r.ticket.epoch, "late"))
        else:
            claimed[r.ticket].append(r)
    for t in plan:
        candidates = claimed[t]
        if not candidates:
            held[t.lane] = "missing_at_close"
        elif len(candidates) != 1:
            held[t.lane] = "conflicting_receipts"
        else:
            r = candidates[0]
            if not r.terminal and r.reset_mm is not None:
                held[t.lane] = "reset_without_terminal"
            else:
                held[t.lane] = {"epoch": t.epoch, "seq": t.seq, "action": t.action,
                                "end_mm": r.end_mm, "terminal": r.terminal,
                                "next_episode": ([t.epoch+1, r.reset_mm]
                                                 if r.terminal and r.reset_mm is not None else None)}
    return {"deadline_ms": deadline_ms, "slots": held, "ignored": sorted(ignored),
            "complete": all(isinstance(held[t.lane], dict) for t in plan)}


def wrong_zip(plan, receipts):
    return {t.lane: r.end_mm for t,r in zip(plan, sorted(receipts, key=lambda r:r.arrival_ms))}


def report():
    return {"version": "paper-vector-v1", "arrival_unit": "ms", "observation_unit": "mm",
            "action_unit": "1", "baseline": seal(PLAN, (RB, RO, RA), 10),
            "late_control": seal(PLAN, (replace(RB, arrival_ms=11), RA), 10),
            "wrong_zip_valid_only": wrong_zip(PLAN, (replace(RB, arrival_ms=7), RA)),
            "correct_reverse_arrival": seal(PLAN, (replace(RB, arrival_ms=7), RA), 10)}


class Checks(unittest.TestCase):
    def test_valid_edge_and_reordering(self):
        ref = seal(PLAN, (RA,RB,RO), 10)
        self.assertTrue(ref["complete"])
        self.assertEqual(ref["slots"]["B"]["end_mm"], -3)
        self.assertEqual(ref["ignored"], [("B",7,"wrong_ticket")])
        for r in permutations((RA,RB,RO)):
            self.assertEqual(seal(PLAN,r,10), ref)

    def test_wrong_zip(self):
        rev = (replace(RB, arrival_ms=7), RA)
        self.assertEqual(wrong_zip(PLAN, rev), {"A": -3, "B": 12})
        self.assertEqual([seal(PLAN, rev, 10)["slots"][k]["end_mm"] for k in ("A","B")],
                         [12,-3])

    def test_terminal_not_reset(self):
        slot = seal(PLAN, (RA,RB), 10)["slots"]["A"]
        self.assertEqual((slot["end_mm"],slot["next_episode"]), (12,[5,-6]))
        bad = seal(PLAN,(replace(RA,terminal=False),RB),10)
        self.assertEqual(bad["slots"]["A"],"reset_without_terminal")
        self.assertFalse(bad["complete"])

    def test_no_backfill(self):
        r = replace(RB, arrival_ms=11)
        out = seal(PLAN,(r,RA),10)
        self.assertEqual(out, seal(PLAN,(RA,r),10))
        self.assertFalse(out["complete"])
        self.assertEqual(out["slots"]["B"],"missing_at_close")
        self.assertTrue(seal(PLAN,(r,RA),11)["complete"])

    def test_conflict_and_full_identity(self):
        for t in (replace(A,epoch=3),replace(A,seq=1),replace(A,action=-1)):
            self.assertEqual(seal(PLAN,(replace(RA,ticket=t),RB),10)["slots"]["A"],
                             "missing_at_close")
        for duplicate in (RA, replace(RA, end_mm=9)):
            self.assertEqual(seal(PLAN,(RA,RB,duplicate),10)["slots"]["A"],
                             "conflicting_receipts")

    def test_independent_set_membership(self):
        for m,n,e,k in product(range(7,13),range(7,13),(7,8),(0,1)):
            rs = (replace(RA,arrival_ms=m),
                  replace(RB,arrival_ms=n,ticket=replace(B,epoch=e)),
                  *((RA,) if k else ()))
            actual = seal(PLAN,rs,10)
            a = (m <= 10) + k
            expected = {name for name,ok in (("A",a==1),("B",e==8 and n<=10)) if ok}
            self.assertEqual({key for key,value in actual["slots"].items()
                              if isinstance(value,dict)}, expected)
            self.assertEqual(actual["complete"],len(expected)==2)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(),sort_keys=True))
    else:
        unittest.main(verbosity=2)
