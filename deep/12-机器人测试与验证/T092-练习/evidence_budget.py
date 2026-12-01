"""Paper priorities and maximum witnessed concepts, not a release decision."""
from dataclasses import dataclass
from itertools import combinations
import sys
import unittest

WEIGHTS={"timing":8,"source":5,"experience":3,"retention":2}
REQUIRED={"timing"}
@dataclass(frozen=True)
class Action:
    id: str
    cost: int
    supports: frozenset
    eligible: bool=True

ACTIONS=(
    Action("a-wide-independent",4,frozenset({"timing","source"})),
    Action("b-user-check",2,frozenset({"experience"})),
    Action("c-archive",1,frozenset({"retention"})),
    Action("d-duplicate-timing",1,frozenset({"timing"}),False),
    Action("e-local-timing",4,frozenset({"timing"})),
)

def alternatives(actions,budget):
    if type(budget)!=int or budget<0 or len({a.id for a in actions})!=len(actions):
        raise ValueError("nonnegative paper budget and unique IDs")
    if any(not a.id or type(a.cost)!=int or a.cost<=0 or not a.supports<=set(WEIGHTS) for a in actions):
        raise ValueError("invalid action cost or role")
    eligible=sorted((a for a in actions if a.eligible),key=lambda x:x.id)
    for size in range(len(eligible)+1):
        for rows in combinations(eligible,size):
            total=sum(x.cost for x in rows)
            seen=set().union(*(x.supports for x in rows))
            if total<=budget and REQUIRED<=seen:
                yield tuple(x.id for x in rows), total, seen

def choose(actions,budget):
    works=list(alternatives(actions,budget))
    if not works:
        return "hard evidence cannot fit",(),tuple(sorted(WEIGHTS))
    best=min(works,key=lambda q:(-sum(WEIGHTS[x] for x in q[2]),q[1],q[0]))
    return "paper plan only",best[0],tuple(sorted(set(WEIGHTS)-best[2]))

class Tests(unittest.TestCase):
    def test_three_budgets(self):
        self.assertEqual(choose(ACTIONS,2),("hard evidence cannot fit",(),tuple(sorted(WEIGHTS))))
        self.assertEqual(choose(ACTIONS,4),("paper plan only",("a-wide-independent",),("experience","retention")))
        self.assertEqual(choose(ACTIONS,7),("paper plan only",("a-wide-independent","b-user-check","c-archive"),()))
    def test_exclusion_not_fixed_by_more_low_quality_data(self):
        self.assertIn("cannot fit",choose(tuple(a for a in ACTIONS if a.cost<4),20)[0])
    def test_justified_union_not_double_counting(self):
        both=tuple(q for q in alternatives(ACTIONS,8) if q[0]==("a-wide-independent","e-local-timing"))[0]
        self.assertEqual(both[2],{"timing","source"})
        self.assertEqual(choose(ACTIONS,8)[1],
                         ("a-wide-independent","b-user-check","c-archive"))
    def test_scale_is_budget_not_requirement(self):
        with self.assertRaises(ValueError): choose(ACTIONS,-1)
        with self.assertRaises(ValueError): choose(ACTIONS+(ACTIONS[0],),12)
    def test_even_matrix_full_is_not_claim(self):
        self.assertEqual(choose(ACTIONS,7)[0],"paper plan only")

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for b in (2,4,7): print(b,choose(ACTIONS,b))
        print("Plan only; no observation, actual test or authorization.")
    else: sys.exit("use --test or no argument")
