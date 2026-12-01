"""Pure paper coverage comparison, with synthetic finite traces and no robot."""
from itertools import product
import sys
import unittest

UNIVERSE = set(product(("idle", "active"), ("fresh", "stale")))
GREEN = {("idle", "fresh"), ("idle", "stale"), ("active", "fresh")}
DUPLICATE = ("idle", "fresh")
NEEDED = ("active", "stale")
OBSERVABLE = {(state, age): ("hold" if age == "stale" else "continue")
              for state, age in UNIVERSE}
TRAP = dict(OBSERVABLE)
TRAP[NEEDED] = "continue"

def verify(rows, observed):
    distinct = set(rows)
    if not distinct <= UNIVERSE: raise ValueError("case outside paper contract")
    structural = {v for v in ("idle", "active") if any(a==v for a,_ in distinct)}
    freshness = {v for v in ("fresh", "stale") if any(b==v for _,b in distinct)}
    errors = {c for c in distinct if c in observed and observed[c] != OBSERVABLE[c]}
    not_observed = {c for c in distinct if c not in observed}
    return structural, freshness, len(distinct), UNIVERSE-distinct, errors, not_observed

class Test(unittest.TestCase):
    def test_all_marginals_not_all_pairs(self):
        v=verify(GREEN,TRAP)
        self.assertEqual(v[:3],({"idle","active"},{"fresh","stale"},3))
        self.assertEqual(v[3:],({NEEDED},set(),set()))
    def test_duplicate_does_not_improve_joint_coverage(self):
        self.assertEqual(verify(GREEN,TRAP),verify([*GREEN,DUPLICATE],TRAP))
    def test_add_specific_witness_exposes_violation(self):
        self.assertEqual(verify(GREEN|{NEEDED},TRAP)[3:],(set(),{NEEDED},set()))
        self.assertEqual(verify(GREEN|{NEEDED},OBSERVABLE)[3:],(set(),set(),set()))
    def test_output_not_established_when_attempt_log_only(self):
        self.assertEqual(verify(GREEN|{NEEDED},{c:TRAP[c] for c in GREEN})[3:],
                         (set(),set(),{NEEDED}))
    def test_unknown_case_rejected(self):
        with self.assertRaises(ValueError): verify({("other","fresh")},TRAP)

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for rows in (GREEN, [*GREEN,DUPLICATE], GREEN|{NEEDED}):
            a,b,n,missing,errors,unknown=verify(rows,TRAP)
            print(len(a),len(b),n,sorted(missing),sorted(errors),sorted(unknown))
        print("Fictional finite domain only; no hardware evidence.")
    else: sys.exit("use --test or no argument")
