from fractions import Fraction as F
from itertools import product
from unittest import TestCase

from paper_visibility import clearance, options, paper_roll, PaperWorld, summarize

POLICIES = ('wait','view','wait_then_view')
ALL = options(*('proved',)*4)
WORLD = tuple(PaperWorld(*x) for x in [(True,True)]*4+[(False,True)]*3+[(False,False)])
# Oracle: explicit whole-session outcomes by first-review and new-view evidence.
EXPECTED = {
 (True,True): ((True,3),(True,5),(True,3)),
 (True,False): ((True,3),(False,10),(True,3)),
 (False,True): ((False,8),(True,5),(True,6)),
 (False,False): ((False,8),(False,10),(False,11)),
}

class TestVisibility(TestCase):
    def test_witnesses(self):
        coarse = (0,4,8,12)
        fine = (0,4,8,9,10,11,12)
        self.assertEqual(clearance(6,coarse),('unproved',F(-1)))
        self.assertEqual(clearance(6,(0,4,6,8,12))[0],'counterexample')
        self.assertEqual(clearance(16,coarse),('proved',F(1)))
        self.assertEqual(clearance(14,coarse),('unproved',F(-1)))
        self.assertEqual(clearance(14,fine),('proved',F(1,2)))
        self.assertEqual(clearance(13,fine)[0],'counterexample')
        self.assertEqual(clearance(F(27,2),fine),('unproved',F(0)))
        with self.assertRaises(ValueError): clearance(6,(1,4,8,12))
        with self.assertRaises(ValueError): clearance(6,(0,8,8,12))

    def test_exact_continuous_oracle(self):
        # Clamp the vertex of the V to the closed domain. Independent analytic minimizer.
        for (c,d), mesh in product(product(range(-20,51),range(1,4)),
                                   ((0,12),(0,4,8,12),(0,4,8,9,10,11,12),tuple(range(13)))):
            centre = F(c,d)
            actual = abs(centre - min(F(12), max(F(0), centre))) - 1
            status, bound = clearance(centre,mesh)
            self.assertLessEqual(bound,actual)
            if status == 'proved':
                self.assertGreater(actual,0)
            elif status == 'counterexample':
                self.assertLessEqual(actual,0)

    def test_gate_truth_table(self):
        for st in product(('proved','unproved','counterexample'),repeat=4):
            keys = {'hold','out','view','back'}
            green = {k for k,v in zip(('hold','out','view','back'),st) if v == 'proved'}
            requirements = ({'hold'},keys-{'hold'},keys)
            expected = tuple(p for p, needed in zip(POLICIES,requirements) if not needed-green)
            got = options(*st)
            self.assertEqual(got,expected)
            for p in set(POLICIES)-set(got):
                self.assertIsNone(paper_roll(p,WORLD[0],got))

    def test_gate_and_cost_oracle(self):
        for values, pairs in EXPECTED.items():
            for p, ref in zip(POLICIES,pairs):
                got = paper_roll(p,PaperWorld(*values),ALL)
                self.assertEqual((got.success,got.ticks),ref)
        rows = [summarize([paper_roll(p,w,ALL) for w in WORLD],6) for p in POLICIES]
        self.assertEqual(rows,[(4,4,F(11,2),F(11),8),
                               (7,7,F(45,8),F(45,7),10),
                               (7,7,F(41,8),F(41,7),11)])
        for seq in product(tuple(EXPECTED),repeat=4):
            for i,p in enumerate(POLICIES):
                expanded = [EXPECTED[x][i] for x in seq]
                done = sum(ok for ok,_ in expanded)
                due = sum(ok and cost <= 6 for ok,cost in expanded)
                total = sum(cost for _,cost in expanded)
                expectation = (done,due,F(total,4),F(total,done) if done else None,
                               max(cost for _,cost in expanded))
                got = summarize([paper_roll(p,PaperWorld(*x),ALL) for x in seq],6)
                self.assertEqual(got,expectation)
        with self.assertRaises(ValueError): summarize([None],6)
