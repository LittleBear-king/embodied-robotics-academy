"""Synthetic fast/slow evidence planning, never an execution or authorization."""
from dataclasses import dataclass
from itertools import combinations
import unittest
import sys

@dataclass(frozen=True)
class Candidate:
    id: str
    clocks: int
    obligations: frozenset
    independent: bool=True

REQUIRED={"boundary-negative","fresh-generation","positive-control"}
CANDIDATES=(
    Candidate("a-positive",1,frozenset({"positive-control"})),
    Candidate("b-boundary",2,frozenset({"boundary-negative"})),
    Candidate("c-generation",2,frozenset({"fresh-generation"})),
    Candidate("d-broad-replay",20,frozenset({"boundary-negative","fresh-generation",
                                             "positive-control","wide-history"})),
    Candidate("e-same-source",1,frozenset({"boundary-negative","fresh-generation"}),False),
    Candidate("f-long-run",60,frozenset({"long-duration"})),
)

def fast_plan(candidates,budget):
    if budget<0 or len({c.id for c in candidates})!=len(candidates) or any(
            not c.id or type(c.clocks)!=int or c.clocks<1 for c in candidates):
        raise ValueError("positive costs and unique candidate IDs needed")
    order=tuple(sorted((c for c in candidates if c.independent),key=lambda c:c.id))
    choices=(q for n in range(len(order)+1) for q in combinations(order,n))
    viable=tuple(q for q in choices if sum(c.clocks for c in q)<=budget
                 and REQUIRED <= set().union(*(c.obligations for c in q)))
    if not viable: return None
    return tuple(c.id for c in min(viable,key=lambda q:(sum(c.clocks for c in q),
                                                      len(q),tuple(c.id for c in q))))

def evidence_budget(first_failure, required, optional, capacity):
    if not first_failure or capacity<0 or any(not name or size<=0 for name,size in
                                  (first_failure,*required,*optional)):
        raise ValueError("positive evidence sizes and names required")
    must=(first_failure,*required)
    all_names=[name for name,_ in (*must,*optional)]
    if len(set(all_names))!=len(all_names):
        raise ValueError("duplicate evidence identity")
    cost=sum(size for _,size in must)
    if cost>capacity:
        return "incomplete: retain original source; do not certify",()
    names=[n for n,_ in must]
    for name,size in optional:
        if size+cost<=capacity:
            names.append(name)
            cost+=size
    return "paper pack only",tuple(names)

class Tests(unittest.TestCase):
    def test_fast_has_independent_negative_and_positive(self):
        self.assertEqual(fast_plan(CANDIDATES,5),("a-positive","b-boundary","c-generation"))
        self.assertIsNone(fast_plan(CANDIDATES,4))
        self.assertEqual(fast_plan(CANDIDATES,80),("a-positive","b-boundary","c-generation"))
    def test_slow_backup_does_not_fix_required_cutoff(self):
        self.assertIsNone(fast_plan(CANDIDATES[:2]+CANDIDATES[3:],5))
        self.assertEqual(fast_plan(CANDIDATES[:2]+CANDIDATES[3:],20),("d-broad-replay",))
    def test_bad_cost_or_duplicate_id(self):
        for c in (CANDIDATES+(CANDIDATES[0],),
                  (Candidate("x",0,frozenset()),)):
            with self.assertRaises(ValueError): fast_plan(c,5)
    def test_first_failure_never_replaced_by_retry(self):
        row=evidence_budget(("first-fail",3),(("input-and-scope",2),),
                            (("later-pass",2),("report-view",1)),6)
        self.assertEqual(row,("paper pack only",("first-fail","input-and-scope","report-view")))
        self.assertEqual(evidence_budget(("first-fail",3),(("input-and-scope",2),),
                                        (("later-pass",1),),4)[1],())
    def test_separate_evidence_rejects_alias(self):
        with self.assertRaises(ValueError):
            evidence_budget(("first",1),(("first",1),),(),3)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for budget in (4,5,20,80): print(budget,fast_plan(CANDIDATES,budget))
        print(evidence_budget(("first failure",3),(("input and scope",2),),
                              (("retry",2),("presentation",1)),6))
        print("Synthetic planning only; no live gate or approvals.")
    else: sys.exit("use --test or no argument")
