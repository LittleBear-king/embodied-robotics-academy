"""Local paper scheduler and immutable first-result record; no actual target."""
from dataclasses import dataclass
from itertools import permutations
from random import Random
import sys
import unittest

STEPS=("refresh","interlude","evaluate")
EXPECTED=("refresh","interlude","evaluate")
BAD=("evaluate","interlude","refresh")

@dataclass(frozen=True)
class Run:
    ordinal: int
    order: tuple
    expected_version: str="paper-fixture-v1"
    observed_version: str="paper-fixture-v1"

def evaluate(run, robust=False):
    if run.ordinal<1 or tuple(sorted(run.order))!=tuple(sorted(STEPS)):
        raise ValueError("need an ordinal and one of each paper step")
    if run.expected_version!=run.observed_version:
        return "invalid"
    fresh=False
    for step in run.order:
        if step=="refresh": fresh=True
        if step=="evaluate":
            return "pass" if (fresh or robust) else "fail"
    raise AssertionError("required step was not executed")

def ledger(runs,robust=False):
    if not runs or [x.ordinal for x in runs]!=list(range(1,len(runs)+1)):
        raise ValueError("no renumbering, omissions or overwrites")
    raw=tuple((x.ordinal,x.order,evaluate(x,robust)) for x in runs)
    return raw,raw[0][2],raw[-1][2]

def sequence(seed):
    rng=Random(seed)
    order=list(STEPS)
    rng.shuffle(order)
    return tuple(order)

class Tests(unittest.TestCase):
    def test_all_orders_have_an_independent_oracle(self):
        rows=[]
        for i,order in enumerate(permutations(STEPS),1):
            state=evaluate(Run(i,order))
            self.assertEqual(state,"pass" if order.index("refresh")<order.index("evaluate") else "fail")
            rows.append(state)
        self.assertEqual((rows.count("pass"),rows.count("fail")),(3,3))
    def test_a_passing_retry_does_not_rewrite_first_failure(self):
        raw,first,last=ledger((Run(1,BAD),Run(2,EXPECTED)))
        self.assertEqual((first,last),("fail","pass"))
        self.assertEqual(len(raw),2)
    def test_untrusted_fixture_is_not_product_failure_or_success(self):
        self.assertEqual(ledger((Run(1,BAD,observed_version="other"),Run(2,EXPECTED)))[1:],
                         ("invalid","pass"))
    def test_seed_and_recorded_permutation_give_same_order(self):
        for seed in (5,10,29):
            a=sequence(seed)
            self.assertEqual(a,sequence(seed))
            self.assertEqual(evaluate(Run(1,a)),evaluate(Run(2,tuple(a))))
    def test_missing_attempt_or_bad_order_rejected(self):
        with self.assertRaises(ValueError): ledger((Run(2,EXPECTED),))
        with self.assertRaises(ValueError): evaluate(Run(1,("refresh","refresh","evaluate")))
    def test_contrast_model_allows_freshness_sync(self):
        self.assertEqual(ledger((Run(1,BAD),Run(2,EXPECTED)),robust=True)[1:],("pass","pass"))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for rows in ((Run(1,BAD),Run(2,EXPECTED)),
                     (Run(1,EXPECTED,observed_version="other"),Run(2,EXPECTED))):
            print(ledger(rows))
        print("paper schedules only; no observed device defects")
    else: sys.exit("use --test or no argument")
