"""Synthetic offline evidence triage, not an acceptance or capability standard."""
from dataclasses import dataclass
from statistics import mean
from math import isfinite
import unittest

LSL, USL, GUARD = 19.90, 20.10, .02


@dataclass(frozen=True)
class Record:
    supplier: str
    source: str
    lot: str
    revision: str
    fixture: str
    selected: bool
    setup_index: int
    mm: float


def point(x):
    if not isfinite(x):
        return "invalid measurement"
    if not LSL <= x <= USL:
        return "outside spec"
    if not LSL + GUARD <= x <= USL - GUARD:
        return "border evidence needed"
    return "clear on this feature"


def evidence(first, parts):
    frozen = (first.supplier, first.source, first.revision, first.fixture)
    if first.selected or first.setup_index != 1 or point(first.mm) != "clear on this feature":
        return "sample only or first review pending"
    if any((r.supplier,r.source,r.revision,r.fixture) != frozen for r in parts):
        return "scope mismatch"
    if first.lot in {r.lot for r in parts}:
        return "first piece lot duplicated in follow-up"
    if any(r.selected or r.setup_index < 2 for r in parts):
        return "follow-up selection or order unknown"
    if len({(r.lot,r.setup_index) for r in parts}) != len(parts):
        return "duplicate observation identity"
    lots = {r.lot for r in parts}
    if len(lots) < 2 or any(sum(r.lot == lot for r in parts) < 3 for lot in lots):
        return "first-piece only; follow-up coverage insufficient"
    subgroups = [[r.mm for r in parts if r.lot == lot] for lot in sorted(lots)]
    if any(point(x) == "invalid measurement" for group in subgroups for x in group):
        return "hold: invalid measurement"
    if any(point(x) == "outside spec" for group in subgroups for x in group):
        return "stop: out-of-spec follow-up observation"
    if max(map(mean,subgroups))-min(map(mean,subgroups)) > .035:
        return "investigate: subgroup shift"
    if any(point(x) != "clear on this feature" for group in subgroups for x in group):
        return "hold: border evidence needed"
    return "limited pilot evidence; no process capability claim"


def rec(s,lot,i,x,selected=False,rev="R07",fixture="J2"):
    return Record(s,s+"-line1",lot,rev,fixture,selected,i,x)


A0 = rec("A","A-pre",1,20.001,True)
B0 = rec("B","B-start",1,20.004)
GOOD = tuple(rec("B",lot,i,x) for lot,xs in (
    ("B1",(20.002,20.009,19.987)),("B2",(20.014,19.995,19.992)))
    for i,x in enumerate(xs,2))
SHIFT = tuple(rec("B",lot,i,x) for lot,xs in (
    ("B1",(19.951,19.958,19.964)),("B2",(20.037,20.054,20.049)))
    for i,x in enumerate(xs,2))


class Tests(unittest.TestCase):
    def test_selected_sample_clear_not_first(self):
        self.assertEqual(point(A0.mm),"clear on this feature")
        self.assertIn("sample only",evidence(A0,()))

    def test_clear_first_unknown_without_followup(self):
        self.assertEqual(point(B0.mm),"clear on this feature")
        self.assertIn("coverage insufficient",evidence(B0,GOOD[:3]))

    def test_all_values_pass_but_batches_shift(self):
        self.assertTrue(all(point(r.mm)=="clear on this feature" for r in SHIFT))
        self.assertEqual(evidence(B0,SHIFT),"investigate: subgroup shift")
        self.assertIn("no process capability claim",evidence(B0,GOOD))

    def test_revision_supplier_fixture_scope(self):
        for r in (rec("C","B2",5,20),rec("B","B2",5,20,rev="R08"),
                  rec("B","B2",5,20,fixture="J3")):
            self.assertEqual(evidence(B0,GOOD+(r,)),"scope mismatch")

    def test_duplicate_and_selection_are_not_new_evidence(self):
        self.assertEqual(evidence(B0,GOOD+(GOOD[0],)),"duplicate observation identity")
        self.assertIn("duplicated",evidence(B0,GOOD+(rec("B",B0.lot,9,20),)))
        self.assertIn("selection",evidence(B0,GOOD+(rec("B","B2",9,20,True),)))

    def test_border_vs_in_spec_vs_stop(self):
        self.assertEqual(point(float("nan")),"invalid measurement")
        self.assertIn("invalid",evidence(B0,GOOD+(rec("B","B2",5,float("nan")),)))
        self.assertEqual(point(20.09),"border evidence needed")
        self.assertEqual(point(20.11),"outside spec")
        self.assertIn("border",evidence(B0,GOOD+(rec("B","B2",5,20.09),)))
        self.assertIn("out-of-spec",evidence(B0,GOOD+(rec("B","B2",5,20.11),)))

    def test_zero_failures_does_not_bound_yield_tightly(self):
        # Hypothetical independent equal-probability Bernoulli trials only.
        self.assertGreater(1-.05**(1/6),.39)


if __name__=="__main__":
    for label,first,group in (("selected-A",A0,()),("first-B",B0,()),
                              ("pilot-B",B0,GOOD),("alt-shift-B",B0,SHIFT)):
        print(label,point(first.mm),evidence(first,group))
    for group in (GOOD,SHIFT):
        print("subgroup means",[(lot,round(mean(r.mm for r in group if r.lot==lot),6))
                                for lot in sorted({r.lot for r in group})])
    unittest.main()
