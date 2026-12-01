"""Paper incident evidence and reconsideration only; never operates a device."""
from dataclasses import dataclass, replace
import unittest
import sys

@dataclass(frozen=True)
class Evidence:
    ordinal: int
    episode: str
    source: str
    kind: str
    ref: str

@dataclass(frozen=True)
class File:
    origin: Evidence
    rest: tuple=()

A=Evidence(1,"paper-a","origin","incident","r0")
REPORT=Evidence(2,"paper-a","reporter","report","r0")
EXIT=Evidence(3,"paper-a","observer","exit-observed","r0")
REVIEW=Evidence(4,"paper-a","independent","reconsider","r0")

def assess(file):
    a=file.origin
    if a.kind!="incident" or a.ordinal!=1 or not all((a.episode,a.source,a.ref)):
        raise ValueError("need fixed first incident")
    kinds={}
    order=1
    for e in file.rest:
        if e.ordinal<=order or e.kind not in ("report","exit-observed","reconsider"):
            raise ValueError("ordered paper record needed")
        order=e.ordinal
        if e.episode!=a.episode or e.ref!=a.ref or not e.source:
            return "foreign witness; keep open"
        if e.kind in kinds:
            return "duplicate witness role; keep open"
        kinds[e.kind]=e
    if "report" not in kinds: return "incident observed, report missing"
    if "exit-observed" not in kinds: return "report exists, exit not independently observed"
    if kinds["exit-observed"].source==a.source:
        return "exit independent evidence missing"
    if "reconsider" not in kinds: return "exit observed, separate review missing"
    if (kinds["reconsider"].ordinal<=max(kinds["report"].ordinal,kinds["exit-observed"].ordinal)
        or kinds["reconsider"].source in {a.source,kinds["exit-observed"].source}):
        return "review too early or not independent"
    return "eligible for paper discussion; no resume permission"

class Tests(unittest.TestCase):
    def test_stages_not_equivalent(self):
        self.assertEqual(assess(File(A)),"incident observed, report missing")
        self.assertEqual(assess(File(A,(REPORT,))),"report exists, exit not independently observed")
        self.assertEqual(assess(File(A,(REPORT,EXIT))),"exit observed, separate review missing")
        self.assertIn("no resume permission",assess(File(A,(REPORT,EXIT,REVIEW))))
    def test_foreign_or_duplicate_not_support(self):
        self.assertEqual(assess(File(A,(REPORT,replace(EXIT,episode="old")))),
                         "foreign witness; keep open")
        self.assertEqual(assess(File(A,(REPORT,replace(REPORT,ordinal=3)))),
                         "duplicate witness role; keep open")
    def test_same_source_and_early_review(self):
        self.assertEqual(assess(File(A,(REPORT,replace(EXIT,source=A.source)))),
                         "exit independent evidence missing")
        self.assertEqual(assess(File(A,(REPORT,replace(REVIEW,ordinal=3),replace(EXIT,ordinal=4)))),
                         "review too early or not independent")
    def test_later_record_does_not_replace_origin(self):
        with self.assertRaises(ValueError): assess(File(REPORT))
        with self.assertRaises(ValueError): assess(File(A,(EXIT,REPORT)))
        self.assertEqual(A.ref,"r0")
    def test_report_can_follow_exit_but_both_precede_review(self):
        exit_before=replace(EXIT,ordinal=2)
        report_after=replace(REPORT,ordinal=3)
        self.assertIn("no resume permission",assess(File(A,(exit_before,report_after,REVIEW))))

    def test_review_same_exit_source_not_independent(self):
        self.assertEqual(assess(File(A,(REPORT,EXIT,replace(REVIEW,source=EXIT.source)))),
                         "review too early or not independent")

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for rows in ((),(REPORT,),(REPORT,EXIT),(REPORT,EXIT,REVIEW)):
            print(assess(File(A,rows)))
    else: sys.exit("use --test or no argument")
