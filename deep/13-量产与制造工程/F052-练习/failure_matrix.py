"""Virtual visibility scenarios; no production tests or physical operations."""
from collections import Counter
from itertools import product
import sys
import unittest


STATIONS=("identity","visual","function","audit")
FAULTS=("wrong_variant","reversed","route_hidden","no_signal",
        "intermittent","long_term","wrong_record")
NOT_TESTED={"long_term"}  # declared exclusion, not a confirmed pass
PLAN={
    ("wrong_variant","identity"),("wrong_variant","audit"),
    ("reversed","visual"),("route_hidden","visual"),
    ("no_signal","function"),("intermittent","function"),
    ("wrong_record","audit"),
}
# Fault presence is known to the independent virtual injection fixture.
# eligible: can this station observe the specified scenario?
# detected: evidence of seeing injected fault, not an actual unit result.
OBS={
    ("wrong_variant","identity"):(True,True),
    ("wrong_variant","audit"):(True,True),
    ("reversed","visual"):(True,True),
    ("route_hidden","visual"):(False,None),
    ("no_signal","function"):(True,True),
    ("intermittent","function"):(True,False),
    # wrong_record/audit required but missing
}


def cell(fault, station, observations=OBS, plan=PLAN):
    if fault in NOT_TESTED:
        return "declared_not_tested"
    if (fault,station) not in plan:
        return "not_planned_here"
    evidence=observations.get((fault,station))
    if evidence is None:
        return "missing"
    eligible, detected=evidence
    if eligible is not True or detected is None:
        return "unknown_visibility"
    return "detected" if detected else "missed"


def ledger(observations=OBS):
    return {(f,s):cell(f,s,observations) for f,s in product(FAULTS,STATIONS)}


class Test(unittest.TestCase):
    def test_counts_and_denominator(self):
        d=ledger()
        self.assertEqual(len(d),28)
        self.assertEqual(Counter(d.values()),{"detected":4,"missed":1,
                         "missing":1,"unknown_visibility":1,
                         "not_planned_here":17,"declared_not_tested":4})
        self.assertEqual(sum(d[p]=="detected" for p in PLAN),4)
        self.assertEqual(len(PLAN),7)

    def test_does_not_turn_an_unknown_into_a_miss(self):
        self.assertEqual(cell("route_hidden","visual"),"unknown_visibility")
        self.assertEqual(cell("intermittent","function"),"missed")
        self.assertEqual(cell("wrong_record","audit"),"missing")

    def test_duplicate_station_not_two_different_faults(self):
        d=ledger()
        detected={fault for (fault,_),val in d.items() if val=="detected"}
        self.assertEqual(detected,{"wrong_variant","reversed","no_signal"})

    def test_no_plan_not_deleted(self):
        self.assertEqual(cell("reversed","function"),"not_planned_here")
        self.assertEqual(cell("long_term","function"),"declared_not_tested")


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        d=ledger()
        print("fault",*STATIONS)
        for f in FAULTS:
            print(f,*(d[f,s] for s in STATIONS))
        print(dict(Counter(d.values())))
    else:
        raise SystemExit("usage: failure_matrix.py [--test]")
