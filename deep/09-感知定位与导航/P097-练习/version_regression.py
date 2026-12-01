"""Frozen synthetic inputs and an independently declared transition manifest."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
import sys
import unittest


@dataclass(frozen=True)
class Config:
    revision: str
    accepts_unknown_coverage: bool
    accepts_implicit_units: bool
    min_margin: Q


@dataclass(frozen=True)
class Case:
    identity: str
    covered: bool | None
    unit_known: bool
    margin: Q | None


OLD=Config("old",True,True,Q(1,10))
NEW=Config("new",False,False,Q(1,4))
CASES=(Case("nominal",True,True,Q(2,5)),
       Case("unknown-coverage",None,True,Q(2,5)),
       Case("implicit-units",True,False,Q(2,5)),
       Case("known-narrow",True,True,Q(9,50)),
       Case("missing-margin",True,True,None),
       Case("known-uncovered",False,True,Q(1,2)))

# Prespecified target outputs: not inferred from executing NEW.
MANIFEST={
    "nominal":("supported","supported",""),
    "unknown-coverage":("supported","coverage_unverified","old unknown-as-usable default"),
    "implicit-units":("supported","unit_unverified","old implicit-unit default"),
    "known-narrow":("supported","supported",""),
    "missing-margin":("margin_unverified","margin_unverified",""),
    "known-uncovered":("uncovered","uncovered",""),
}
UNKNOWN={"margin_unverified"}


def decide(c, cfg):
    if c.covered is False:
        return "uncovered","provided_negative_coverage"
    if c.covered is None and not cfg.accepts_unknown_coverage:
        return "coverage_unverified","accepts_unknown_coverage"
    if not c.unit_known and not cfg.accepts_implicit_units:
        return "unit_unverified","accepts_implicit_units"
    if c.margin is None:
        return "margin_unverified","missing_margin_input"
    if c.margin<cfg.min_margin:
        return "below_margin","min_margin"
    return "supported","within_configuration_contract"


def compare(cases, old=OLD, new=NEW, manifest=MANIFEST):
    cases=tuple(cases)
    if len({c.identity for c in cases}) != len(cases) or {c.identity for c in cases}!=manifest.keys():
        raise ValueError("frozen roster does not match declared contract")
    if not old.revision or not new.revision or old.revision==new.revision:
        raise ValueError("distinct config revisions required")
    rows=[]
    for c in cases:
        a,why_a=decide(c,old); b,why_b=decide(c,new)
        expected_a,expected_b,retire=manifest[c.identity]
        if a!=expected_a:
            status="baseline_conflict"
        elif b!=expected_b:
            status="candidate_regression"
        elif a in UNKNOWN or b in UNKNOWN:
            status="unresolved_evidence"
        else:
            status="declared_change" if a!=b else "compatible_for_case"
        rows.append((c.identity,a,b,status,why_a,why_b,retire))
    return tuple(rows)


class Test(unittest.TestCase):
    def test_frozen_diff_status_and_retired_assumptions(self):
        rows={r[0]:r[1:] for r in compare(CASES)}
        self.assertEqual(rows["nominal"][:3],("supported","supported","compatible_for_case"))
        self.assertEqual(rows["known-narrow"][:3],("supported","below_margin","candidate_regression"))
        self.assertEqual(rows["known-narrow"][4],"min_margin")
        self.assertEqual(rows["missing-margin"][:3],
                         ("margin_unverified","margin_unverified","unresolved_evidence"))
        self.assertEqual(rows["unknown-coverage"][2],"declared_change")
        self.assertEqual(rows["implicit-units"][-1],"old implicit-unit default")

    def test_min_margin_counterfactual_changes_only_narrow_case(self):
        before=compare(CASES)
        after=compare(CASES,new=replace(NEW,min_margin=Q(1,10)))
        self.assertEqual(tuple(a[0] for a,b in zip(before,after) if a!=b),("known-narrow",))
        self.assertEqual(after[3][3],"compatible_for_case")

    def test_bad_baseline_not_falsely_new_regression(self):
        result=compare(CASES,old=replace(OLD,min_margin=Q(1,4)))
        self.assertEqual(result[3][3],"baseline_conflict")
        self.assertEqual(result[5][3],"compatible_for_case")

    def test_duplicate_missing_and_unannounced_inverse_rejected_as_clean(self):
        for rows in (CASES[:-1],CASES+(CASES[-1],)):
            with self.assertRaises(ValueError):
                compare(rows)
        altered=compare(CASES,new=replace(NEW,accepts_implicit_units=True))
        self.assertEqual(altered[2][3],"candidate_regression")


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        print("old",OLD,"new",NEW)
        for row in compare(CASES): print(row)
    else:
        raise SystemExit("usage: version_regression.py [--test]")
