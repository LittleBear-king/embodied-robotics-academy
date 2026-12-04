"""Exact finite synthetic schedules; no environment or data dependencies."""
from fractions import Fraction as F
from itertools import product
import json
import math
import sys
import unittest


def visit_probabilities(steps, use_local):
    if not steps or steps[0] < 1 or any(y <= x for x,y in zip(steps,steps[1:])):
        raise ValueError("require strictly increasing 1-based event identity")
    clocks = range(1,len(steps)+1) if use_local else steps
    return tuple(F(1,2*k) for k in clocks)


def hit(probs):
    if any(not 0 <= p <= 1 for p in probs):
        raise ValueError("invalid hazard")
    return 1-math.prod((1-p for p in probs),start=F(1))


def finite(index, end=4):
    if index < 0 or end < 1:
        raise ValueError("invalid schedule")
    return 1-F(9,10)*min(F(index,end),F(1))


def sequence_oracle(probs):
    s = F(0)
    for events in product((False,True),repeat=len(probs)):
        if any(events):
            s += math.prod((p if event else 1-p for event,p in zip(events,probs)),
                           start=F(1))
    return s


def exhaustive():
    n = 0
    for k in range(1,6):
        for probs in product((F(0),F(1,5),F(1,2),F(1)),repeat=k):
            if hit(probs) != sequence_oracle(probs):
                raise ValueError(probs)
            n += 1
    return n


def report():
    steps = (1,3,7,15)
    a, b = visit_probabilities(steps,False), visit_probabilities(steps,True)
    return {"global":a,"local":b,"hit_global":hit(a),"hit_local":hit(b),
            "finite_floor":[finite(i) for i in range(7)],
            "equal_exposure_sums_distinct_hit":[hit((F(2,5),F(1,10))),
                                                 hit((F(1,4),F(1,4)))],
            "schedule_restart_mutant_at_resume":finite(0),
            "schedule_correct_at_resume":finite(3),
            "oracle_cases":exhaustive()}


class Tests(unittest.TestCase):
    def test_clocks(self):
        r = report()
        self.assertEqual(r["global"],(F(1,2),F(1,6),F(1,14),F(1,30)))
        self.assertEqual(r["local"],(F(1,2),F(1,4),F(1,6),F(1,8)))
        self.assertEqual((r["hit_global"],r["hit_local"]),(F(631,1008),F(93,128)))

    def test_floor_and_resume(self):
        r = report()
        self.assertEqual(r["finite_floor"],[1,F(31,40),F(11,20),F(13,40),F(1,10),F(1,10),F(1,10)])
        self.assertEqual(r["schedule_correct_at_resume"],F(13,40))
        self.assertEqual(r["schedule_restart_mutant_at_resume"],1)

    def test_equal_exposure(self):
        self.assertEqual(report()["equal_exposure_sums_distinct_hit"],[F(23,50),F(7,16)])

    def test_empty_and_edges(self):
        self.assertEqual(hit(()), 0)
        self.assertEqual(hit((F(0),F(1))), 1)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            visit_probabilities((1,1,3),False)
        with self.assertRaises(ValueError):
            hit((F(2),))

    def test_independent(self):
        self.assertEqual(exhaustive(),1364)


if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        print(json.dumps(report(), sort_keys=True, default=str))
    else:
        unittest.main()
