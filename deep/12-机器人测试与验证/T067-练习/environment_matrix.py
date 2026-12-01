"""Synthetic categorical coverage and exact factorial contrasts. No physical tests."""
from fractions import Fraction as Q
from itertools import product, combinations
from math import prod
import sys
import unittest

FACTORS=("T","V","D","P")
FULL=tuple(product((-1,1),repeat=4))
ONE=tuple(x for x in FULL if x.count(1)<=1)
HALF=tuple(x for x in FULL if prod(x)==1)

def missing(rows):
    rows=tuple(rows)
    if any(len(x)!=4 or not set(x)<= {-1,1} for x in rows):
        raise ValueError("need four declared categorical levels")
    return tuple(x for x in FULL if x not in rows)

def pair_misses(rows):
    missing(rows)
    return {(i,j):tuple(sorted(set(product((-1,1),repeat=2))
                             -{(x[i],x[j]) for x in rows}))
            for i,j in combinations(range(4),2)}

def risk(row):
    t,v,d,p=row
    return 4 if t==1 and p==1 else 0

def contrast(table, term):
    if missing(table) or not term or tuple(sorted(set(term)))!=term or max(term)>=4 or min(term)<0:
        raise ValueError("exact full balanced design and a unique valid term required")
    return Q(sum(prod(row[i] for i in term)*value for row,value in table.items()),len(FULL))

class Tests(unittest.TestCase):
    def test_each_one_factor_present_not_each_pair(self):
        self.assertEqual(len(ONE),5)
        self.assertTrue(all({x[i] for x in ONE}=={-1,1} for i in range(4)))
        self.assertEqual(set(pair_misses(ONE).values()),{((1,1),)})
        self.assertEqual(sum(bool(risk(x)) for x in ONE),0)
        self.assertEqual(sum(bool(risk(x)) for x in FULL),4)
    def test_half_has_pair_coverage_not_full_coverage(self):
        self.assertEqual(len(HALF),8)
        self.assertTrue(all(not miss for miss in pair_misses(HALF).values()))
        self.assertEqual(len(missing(HALF)),8)
    def test_half_alias(self):
        self.assertTrue(all(x[0]*x[3]==x[1]*x[2] for x in HALF))
        self.assertTrue(any(x[0]*x[3]!=x[1]*x[2] for x in FULL))
    def test_exact_with_independent_difference(self):
        table={x:risk(x) for x in FULL}
        for term in ((0,),(3,),(0,3)):
            pos=[risk(x) for x in FULL if prod(x[i] for i in term)==1]
            neg=[risk(x) for x in FULL if prod(x[i] for i in term)==-1]
            self.assertEqual(len(pos),8)
            self.assertEqual(contrast(table,term),Q(sum(pos)-sum(neg),16))
            self.assertEqual(contrast(table,term),1)
        self.assertEqual(contrast(table,(1,2)),0)
        means={(t,p):Q(sum(risk(x) for x in FULL if (x[0],x[3])==(t,p)),4)
               for t,p in product((-1,1),repeat=2)}
        self.assertEqual(means[1,1]-means[-1,1]-means[1,-1]+means[-1,-1],
                         4*contrast(table,(0,3)))
    def test_duplicate_row_not_a_new_cell(self):
        target=FULL[0]
        repeated=FULL[1:]+(FULL[1],)
        self.assertEqual(len(repeated),16)
        self.assertEqual(missing(repeated),(target,))
        self.assertTrue(all(not miss for miss in pair_misses(repeated).values()))

    def test_distinct_models_agree_on_half_only(self):
        def second(row):
            t,v,d,p=row
            return 1+t+p+v*d
        self.assertTrue(all(risk(row)==second(row) for row in HALF))
        witness=(1,-1,-1,-1)
        self.assertEqual(risk(witness),0)
        self.assertEqual(second(witness),2)

    def test_rejects_nonphysical_inference_from_partial_data(self):
        with self.assertRaises(ValueError): contrast({x:risk(x) for x in HALF},(0,3))
        with self.assertRaises(ValueError): missing(((0,1,1,1),))

if __name__=="__main__":
    if sys.argv[1:]==["--test"]: unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv)==1:
        for name,rows in (("one-at-a-time",ONE),("half",HALF),("full",FULL)):
            print(name,len(rows),"missing",len(missing(rows)),
                  "pair holes",sum(map(len,pair_misses(rows).values())),
                  "visible synthetic response rows",sum(bool(risk(row)) for row in rows))
        print("synthetic coverage only; no actual environmental or product claim")
    else: sys.exit("use --test or no argument")
