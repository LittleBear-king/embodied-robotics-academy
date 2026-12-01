"""Deterministic paper evidence package; no devices, approval, or file writes."""
from collections import Counter
from dataclasses import dataclass, replace
import sys
import unittest


@dataclass(frozen=True)
class Fact:
    case_id: str
    revision: str
    kind: str
    eligible: bool | None
    tick: int


REQUIRED = (("fixture", 0), ("gauge", 0), ("route", 1),
            ("first_article", 1), ("control_record", 2), ("history", 2))


def review(case_id, revision, facts):
    summary = []
    for kind, expected_stage in REQUIRED:
        options = [f for f in facts if f.kind == kind]
        if not options:
            code = "missing"
        elif len(options) > 1:
            code = "conflict"
        else:
            f = options[0]
            if f.case_id != case_id or f.revision != revision:
                code = "wrong_identity"
            elif f.tick!=expected_stage:
                code = "wrong_stage"
            elif f.eligible is None:
                code = "unverified"
            else:
                code = "matched" if f.eligible else "not_eligible"
        summary.append((kind,code))
    codes = {code for _,code in summary}
    if codes & {"conflict","wrong_identity","wrong_stage","not_eligible"}:
        state = "hold"
    elif codes & {"missing","unverified"}:
        state = "pending"
    else:
        state = "candidate"
    return state,tuple(summary)


def nominal(case_id="virtual-A", revision="r2"):
    return tuple(Fact(case_id,revision,k,True,t) for k,t in REQUIRED)


def cases():
    a=nominal()
    yield "ready_draft", a
    yield "fixture_revision_changed", (replace(a[0],revision="r1"),)+a[1:]
    yield "no_gauge", a[:1]+a[2:]
    yield "route_ambiguous", a[:2]+(replace(a[2],eligible=None),)+a[3:]
    yield "first_article_too_early", a[:3]+(replace(a[3],tick=0),)+a[4:]
    yield "record_unfit", a[:4]+(replace(a[4],eligible=False),)+a[5:]
    yield "history_conflicting_duplicate", a+(replace(a[-1],eligible=False),)
    yield "restored_case_snapshot", (*a[:1],replace(a[1],eligible=True),*a[2:])


class Tests(unittest.TestCase):
    def test_full_package_and_matrix(self):
        self.assertEqual(Counter(review("virtual-A","r2",data)[0] for _,data in cases()),
                         {"candidate":2,"pending":2,"hold":4})

    def test_does_not_hide_missing_when_rejecting(self):
        a=nominal()
        state,rows=review("virtual-A","r2",(replace(a[0],revision="r1"),)+a[2:])
        self.assertEqual((state,len(rows),dict(rows)["fixture"],dict(rows)["gauge"]),
                         ("hold",6,"wrong_identity","missing"))

    def test_stage_and_identity(self):
        a=nominal()
        for change,reason in (({"tick":0},"wrong_stage"),({"case_id":"B"},"wrong_identity")):
            data=a[:3]+(replace(a[3],**change),)+a[4:]
            self.assertEqual(dict(review("virtual-A","r2",data)[1])["first_article"],reason)

    def test_unknown_does_not_prove_failure(self):
        a=nominal()
        data=a[:2]+(replace(a[2],eligible=None),)+a[3:]
        self.assertEqual((review("virtual-A","r2",data)[0],
                          dict(review("virtual-A","r2",data)[1])["route"]),("pending","unverified"))

    def test_restore_is_new_snapshot(self):
        a=nominal()
        old=a[:1]+a[2:]
        self.assertEqual(review("virtual-A","r2",old)[0],"pending")
        now=old+(a[1],)
        self.assertEqual(review("virtual-A","r2",now)[0],"candidate")
        self.assertEqual(review("virtual-A","r2",old)[0],"pending")


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for name,data in cases():
            print(name,*review("virtual-A","r2",data))
    else:
        raise SystemExit("usage: station_gate.py [--test]")
