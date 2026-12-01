"""Two independently expressed paper-rubric classifiers; no hardware."""
from dataclasses import dataclass, replace
from itertools import product
from collections import Counter
import sys
import unittest


@dataclass(frozen=True)
class Card:
    expected: str = "virtual-A"
    measured: str | None = "virtual-A"
    guide_ok: bool | None = True
    phase: str | None = "after_change"
    reading: int | None = 3
    reading_eligible: bool | None = True


def checklist(c):
    # Rubric A: clauses with explicit pending and conflict tags.
    unknown = set()
    conflict = set()
    for value, expected, key in ((c.measured,c.expected,"identity"),
                                 (c.guide_ok,True,"guide"),
                                 (c.phase,"after_change","phase")):
        if value is None:
            unknown.add(key)
        elif value != expected:
            conflict.add(key)
    if c.reading_eligible is None:
        unknown.add("eligibility")
    elif c.reading_eligible is False:
        conflict.add("eligibility")
    elif not unknown and not conflict:
        if c.reading is None:
            unknown.add("reading")
        elif not -4<=c.reading<=4:
            conflict.add("reading")
    return ("hold" if conflict else "pending" if unknown else "candidate",
            tuple(sorted(conflict)), tuple(sorted(unknown)))


def lookup(c):
    # Rubric B: tri-state evidence columns; numeric rule eligible only
    # when every contextual column is proven.
    labels = ("identity","guide","phase","eligibility","reading")
    values = (
        "?" if c.measured is None else "+" if c.measured==c.expected else "-",
        {None:"?",True:"+",False:"-"}[c.guide_ok],
        {None:"?","after_change":"+"}.get(c.phase,"-"),
        {None:"?",True:"+",False:"-"}[c.reading_eligible],
    )
    numeric = (("?" if c.reading is None else "+" if abs(c.reading)<5 else "-")
               if values==("+","+","+","+") else "x")
    state = "hold" if "-" in values+(numeric,) else "pending" if "?" in values+(numeric,) else "candidate"
    paired = list(zip(labels,values+(numeric,),strict=True))
    return state, tuple(sorted(k for k,v in paired if v=="-")), tuple(sorted(k for k,v in paired if v=="?"))


def fixtures():
    c = Card()
    yield "normal",c
    yield "edge",replace(c,reading=-4)
    yield "outside",replace(c,reading=5)
    yield "wrong_object",replace(c,measured="virtual-B",reading=0)
    yield "old_phase",replace(c,phase="before_change")
    yield "guide_unknown",replace(c,guide_ok=None)
    yield "reading_missing",replace(c,reading=None)
    yield "no_qualification",replace(c,reading_eligible=None,reading=50)
    yield "identity_missing",replace(c,measured=None)
    yield "multiple",replace(c,guide_ok=False,phase=None,reading_eligible=False)


class Tests(unittest.TestCase):
    def test_golden_cards(self):
        expected=["candidate","candidate","hold","hold","hold",
                  "pending","pending","pending","pending","hold"]
        self.assertEqual([checklist(c)[0] for _,c in fixtures()], expected)

    def test_all_405_combinations(self):
        grid=product(("virtual-A","virtual-B",None),(True,False,None),
                     ("after_change","before_change",None),(True,False,None),
                     (-5,-4,4,5,None))
        cases=0
        for measured,guide,phase,eligible,value in grid:
            c=Card(measured=measured,guide_ok=guide,phase=phase,
                   reading_eligible=eligible,reading=value)
            self.assertEqual(checklist(c),lookup(c))
            cases+=1
        self.assertEqual(cases,405)

    def test_multi_cause_retained(self):
        c=Card(guide_ok=False,phase=None,reading_eligible=False)
        self.assertEqual(checklist(c),("hold",("eligibility","guide"),("phase",)))

    def test_value_suppressed_until_context(self):
        self.assertEqual(checklist(Card(reading_eligible=None,reading=50)),
                         ("pending",(),("eligibility",)))

    def test_both_boundaries_and_counts(self):
        results=[checklist(Card(reading=v))[0] for v in (-5,-4,4,5)]
        self.assertEqual(results,["hold","candidate","candidate","hold"])
        self.assertEqual(Counter(checklist(c)[0] for _,c in fixtures()),
                         {"candidate":2,"pending":4,"hold":4})


if __name__=="__main__":
    if sys.argv[1:]==["--test"]:
        unittest.main(argv=[sys.argv[0]],verbosity=2)
    elif not sys.argv[1:]:
        for name,c in fixtures():
            print(name,checklist(c), lookup(c))
    else:
        raise SystemExit("usage: first_article.py [--test]")
