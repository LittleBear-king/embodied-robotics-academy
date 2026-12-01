"""Finite synthetic requirement/risk coverage; does not execute any test target."""
from itertools import combinations
import unittest
import sys

DEPS={
    "clock": {"freshness","replay"},
    "freshness": {"handoff"},
    "replay": set(),
    "handoff": set(),
    "frame": {"projection","handoff"},
    "projection": set(),
    "alarm": set(),
}
MANDATORY={"alarm"}
TESTS={
    "a_alarm": {"alarm"},
    "b_clock": {"freshness","replay"},
    "c_handoff": {"handoff"},
    "d_frame": {"projection","handoff"},
    "e_display": {"decorative"},
    "f_stale_inputs": {"freshness"},
}
BINDINGS={"clock":"r7","frame":"r3"}
TEST_EDGES={k:(v,"r1") for k,v in TESTS.items()}

def impacted(changed):
    if not changed or set(changed)-set(BINDINGS):
        raise ValueError("unknown change scope")
    pending=list(changed)
    visited=set()
    goals=set(MANDATORY)
    while pending:
        nxt=pending.pop()
        if nxt in visited: continue
        visited.add(nxt)
        pending.extend(DEPS[nxt])
        if nxt not in BINDINGS:
            goals.add(nxt)
    return goals

def pick(required, tests, revision="r1", maximum=None):
    if not required or not revision or (maximum is not None and maximum<0):
        raise ValueError("invalid goal or budget")
    eligible={k:v for k,(v,version) in tests.items() if version==revision}
    order=sorted(eligible)
    limit=len(order) if maximum is None else min(maximum,len(order))
    for size in range(limit+1):
        for group in combinations(order,size):
            if required<=set().union(*(eligible[k] for k in group)):
                return group
    return None

def assessment(changed, tests=TEST_EDGES, maximum=None):
    goals=impacted(changed)
    return tuple(sorted(goals)),pick(goals,tests,maximum=maximum)

class Checks(unittest.TestCase):
    def test_distinct_scope_keeps_common_risk(self):
        self.assertEqual(assessment(("clock",)),
            (("alarm","freshness","handoff","replay"),("a_alarm","b_clock","c_handoff")))
        self.assertEqual(assessment(("frame",)),
            (("alarm","handoff","projection"),("a_alarm","d_frame")))
        self.assertEqual(assessment(("clock","frame"))[1],("a_alarm","b_clock","d_frame"))
    def test_stale_or_empty_mapping_not_pass(self):
        bad=dict(TEST_EDGES)
        bad["a_alarm"]=(TESTS["a_alarm"],"r0")
        self.assertIsNone(assessment(("frame",),bad)[1])
        self.assertIsNone(pick({"alarm"},{},maximum=0))
    def test_budget_not_silently_dropped(self):
        self.assertIsNone(assessment(("clock",),maximum=2)[1])
        self.assertEqual(assessment(("frame",),maximum=2)[1],("a_alarm","d_frame"))
    def test_direct_witness_lower_bound(self):
        clock=impacted(("clock",))
        unique_alarm={k for k,v in TESTS.items() if "alarm" in v}
        unique_replay={k for k,v in TESTS.items() if "replay" in v}
        handoff={k for k,v in TESTS.items() if "handoff" in v}
        self.assertTrue({"alarm","replay","handoff"}<=clock)
        self.assertTrue(all(not a&b for a,b in combinations((unique_alarm,unique_replay,handoff),2)))
    def test_unknown_scope_fails_closed(self):
        for changed in ((),("not_declared",),("clock","other")):
            with self.assertRaises(ValueError): impacted(changed)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for scope in (("clock",),("frame",),("clock","frame")):
            print(scope,assessment(scope), "two slots:",assessment(scope,maximum=2)[1])
        print("synthetic recommendations only; no actual regression executions")
    else: sys.exit("use --test or no argument")
