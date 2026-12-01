"""Paper-only control-plan fixture. No equipment controls or production thresholds."""
import sys
import unittest
from dataclasses import dataclass, replace
from collections import Counter


@dataclass(frozen=True)
class Rule:
    characteristic: str
    due_on: tuple
    record: str
    response: str


PLAN = (
    Rule("datum", ("first","change"), "datum_sheet", "hold"),
    Rule("variant", ("first","change","unit"), "identity", "hold"),
    Rule("route", ("first","change","unit"), "route_card", "hold"),
    Rule("orientation", ("first","change","unit"), "orientation_card", "hold"),
    Rule("gauge", ("first","change","shift"), "gauge_log", "hold"),
    Rule("reference", ("first","change","shift"), "reference_log", "hold"),
    Rule("fastener_record", ("first","unit"), "operation_ledger", "review"),
    Rule("surface", ("first","batch"), "surface_record", "review"),
    Rule("retention", ("first","batch"), "retention_record", "hold"),
    Rule("transfer", ("batch","end"), "handoff_ledger", "review"),
)


@dataclass(frozen=True)
class Record:
    event_id: str
    record: str
    clear: bool | None


def review(event, event_id, by_feature):
    if event not in {trigger for rule in PLAN for trigger in rule.due_on}:
        raise ValueError("unknown virtual event")
    critical=[]
    unknown=[]
    warnings=[]
    detail=[]
    for rule in PLAN:
        key = rule.characteristic
        if event not in rule.due_on:
            detail.append((key,"not_due"))
            continue
        e=by_feature.get(key)
        if e is None:
            detail.append((key,"missing"))
            unknown.append(key)
        elif e.event_id!=event_id or e.record!=rule.record:
            detail.append((key,"wrong_record"))
            critical.append(key)
        elif e.clear is None:
            detail.append((key,"unevaluated"))
            unknown.append(key)
        elif e.clear is False:
            detail.append((key,"abnormal"))
            (critical if rule.response=="hold" else warnings).append(key)
        else:
            detail.append((key,"evidenced"))
    state = "hold" if critical else "pending" if unknown else "review" if warnings else "candidate"
    return state, tuple(detail), (tuple(critical),tuple(unknown),tuple(warnings))


def baseline(event, event_id="paper-01"):
    return {r.characteristic:Record(event_id,r.record,True)
            for r in PLAN if event in r.due_on}


class Test(unittest.TestCase):
    def test_unknown_trigger_not_a_candidate(self):
        with self.assertRaises(ValueError):
            review("typo","paper-01",{})

    def test_schedule_independent_counts(self):
        self.assertEqual({e:len(baseline(e)) for e in
                          ("first","change","unit","shift","batch","end")},
                         {"first":9,"change":6,"unit":4,"shift":2,"batch":3,"end":1})

    def test_missing_due_not_equivalent_to_not_due(self):
        event_id="work"
        b=baseline("shift",event_id)
        del b["gauge"]
        state,rows,reasons=review("shift",event_id,b)
        self.assertEqual(state,"pending")
        self.assertEqual(dict(rows)["gauge"],"missing")
        self.assertEqual(dict(rows)["datum"],"not_due")
        self.assertEqual(reasons[1],("gauge",))

    def test_wrong_version_cannot_borrow_a_clear(self):
        b=baseline("change")
        b["datum"]=replace(b["datum"],event_id="old")
        self.assertEqual(review("change","paper-01",b)[0],"hold")

    def test_response_and_denominator(self):
        b=baseline("batch")
        b["surface"]=replace(b["surface"],clear=False)
        state,d,_=review("batch","paper-01",b)
        self.assertEqual(state,"review")
        self.assertEqual(Counter(v for _,v in d),{"not_due":7,"evidenced":2,"abnormal":1})
        b["retention"]=replace(b["retention"],clear=False)
        self.assertEqual(review("batch","paper-01",b)[0],"hold")

    def test_combination_keeps_three_reason_sets(self):
        b=baseline("first")
        b["variant"]=replace(b["variant"],clear=False)
        del b["gauge"]
        b["surface"]=replace(b["surface"],clear=False)
        self.assertEqual(review("first","paper-01",b)[2],
                         (("variant",),("gauge",),("surface",)))


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for event in ("first","change","unit","shift","batch","end"):
            print(event, *review(event,"paper-01",baseline(event)))
    else:
        raise SystemExit("usage: control_plan.py [--test]")
