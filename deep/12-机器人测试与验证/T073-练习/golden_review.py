"""Synthetic golden-output review only. Does not rewrite any baseline."""
from dataclasses import dataclass, replace
import unittest
import sys

@dataclass(frozen=True)
class Output:
    label: str
    entry: int
    finish: int
    positions: tuple
    safety_limit_hit: bool

BASE=Output("legacy",2,7,(0,1,3,4),False)
EXPECTED=Output("route",2,7,(0,1,3,4),False) # separately supplied by problem owner
SCOPES={"label"}

def delta(a,b):
    return {key for key in a.__dataclass_fields__ if getattr(a,key)!=getattr(b,key)}

def review(observed, baseline=BASE, expected=EXPECTED, allowed=SCOPES,
           evidence_sources=("manual-witness","runner-log")):
    changed=delta(baseline,observed)
    if len(evidence_sources)!=2 or not all(evidence_sources) or len(set(evidence_sources))!=2:
        return "independence not established",changed
    if delta(expected,observed):
        return "independent expected output disagrees",changed
    if changed-allowed:
        return "changed outside approved paper scope",changed
    return ("review candidate, not applied" if changed else "unchanged"),changed

class Evidence(unittest.TestCase):
    def test_intended_rename_not_applied(self):
        self.assertEqual(review(EXPECTED),("review candidate, not applied",{"label"}))
        self.assertEqual(BASE.label,"legacy")
    def test_same_pretty_endpoint_hides_earlier_motion(self):
        observed=replace(EXPECTED,positions=(0,2,2,4))
        self.assertEqual(observed.positions[-1],EXPECTED.positions[-1])
        self.assertEqual(review(observed),("independent expected output disagrees",{"label","positions"}))
    def test_even_matching_expected_needs_scope(self):
        change=replace(EXPECTED,safety_limit_hit=True)
        self.assertEqual(review(change,expected=change),
                         ("changed outside approved paper scope",{"label","safety_limit_hit"}))
    def test_different_names_not_source_independence_proof(self):
        self.assertEqual(review(EXPECTED,evidence_sources=("runner-log","runner-log"))[0],
                         "independence not established")
    def test_required_rename_not_satisfied_by_old_equality(self):
        self.assertEqual(review(BASE),
                         ("independent expected output disagrees",set()))

    def test_no_effect_and_wrong_timing(self):
        self.assertEqual(review(BASE,expected=BASE),("unchanged",set()))
        self.assertEqual(review(replace(EXPECTED,finish=8))[0],
                         "independent expected output disagrees")

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for label,item in (("intentional",EXPECTED),
                           ("same endpoint",replace(EXPECTED,positions=(0,2,2,4))),
                           ("timing",replace(EXPECTED,finish=8))):
            state,fields=review(item)
            print(label,state,sorted(fields))
        print("read-only synthetic review; no update or approval")
    else: sys.exit("use --test or no argument")
