"""Finite offline paper test planning. No actual device or profiler."""
from itertools import product, combinations
import unittest
import sys

DOMAIN=tuple(product((0,1),repeat=3))
PAIRS=tuple(combinations(range(3),2))
BASE=(0,0,0)
CRITICAL=(1,1,1)
EVEN=tuple(r for r in DOMAIN if sum(r)%2==0)

def tokens(rows):
    if any(r not in DOMAIN for r in rows):
        raise ValueError("undeclared row")
    return {(i,j,r[i],r[j]) for r in rows for i,j in PAIRS}

def oracle(rows):
    return sum(any(r[i]==x and r[j]==y for r in rows)
               for i,j in PAIRS for x,y in product((0,1),repeat=2))

def plan(limit,required=(),domain=DOMAIN):
    unique=set(domain)
    if not unique or len(unique)!=len(domain) or any(r not in DOMAIN for r in unique):
        raise ValueError("bad allowed domain")
    necessary=set(required)
    if not necessary<=unique or not 0<=limit<=len(unique) or len(necessary)>limit:
        raise ValueError("impossible budget/domain")
    choices=(r for r in combinations(sorted(unique),limit) if necessary<=set(r))
    return min(choices,key=lambda r:(-len(tokens(r)),r))

class Evidence(unittest.TestCase):
    def test_coverage_baseline_and_risk(self):
        self.assertEqual(len(tokens(EVEN)),12)
        self.assertNotIn(CRITICAL,EVEN)
        risk=plan(4,(BASE,CRITICAL))
        self.assertEqual(len(tokens(risk)),10)
        self.assertTrue({BASE,CRITICAL}<=set(risk))
    def test_five_rows_allow_both_goals(self):
        found=plan(5,(BASE,CRITICAL))
        self.assertEqual(len(tokens(found)),12)
        self.assertEqual(len(tokens(EVEN+(CRITICAL,))),12)
    def test_brute_membership_oracle(self):
        for count in range(9):
            for rows in combinations(DOMAIN,count):
                self.assertEqual(len(tokens(rows)),oracle(rows))
    def test_duplicate_not_coverage_and_version_constraints(self):
        self.assertEqual(tokens(EVEN+EVEN),tokens(EVEN))
        allowed=tuple(r for r in DOMAIN if not (r[0]==1 and r[1]==1))
        self.assertEqual(len(tokens(allowed)),11)
        with self.assertRaises(ValueError): plan(4,(CRITICAL,),allowed)
    def test_locked_four_cannot_be_repaired_with_just_one(self):
        locked=(BASE,CRITICAL,(0,1,1),(1,0,0))
        self.assertEqual(len(tokens(locked)),10)
        self.assertEqual(len(tokens(plan(5,locked))),11)

    def test_infeasible_required_more_than_budget(self):
        with self.assertRaises(ValueError): plan(1,(BASE,CRITICAL))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for label,rows in (("pair only",EVEN),("required four",plan(4,(BASE,CRITICAL))),
                           ("required five",plan(5,(BASE,CRITICAL)))):
            print(label,rows,"coverage",len(tokens(rows)),"/12",
                  "trigger witness",CRITICAL in rows)
        print("paper coverage only; no physical or statistical guarantee")
    else: sys.exit("use --test or no argument")
