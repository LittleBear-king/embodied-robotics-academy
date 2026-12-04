import unittest
from dataclasses import replace
from itertools import product
from audit import A,B,choose,occupancy,first_validation_hit

class Audit(unittest.TestCase):
    def test_cross_budget_reversal(self):
        for cap, a, b in [
           ((4,9,2),('A2',6),('B1',3)),
           ((7,6,2),('A1',5),('B3',9)),
           ((6,9,2),('A3',4),('B2',8))]:
            self.assertEqual(choose(A,cap)[1:],a)
            self.assertEqual(choose(B,cap)[1:],b)
    def test_independent_scalar_predicates(self):
        for e,g,h in product(range(9),range(11),range(4)):
            expected_a= ('selected-not-evaluated','A4',None) if e>=8 and g>=10 and h>=3 else (
                ('measured','A3',4) if e>=6 and g>=9 and h>=2 else (
                ('measured','A2',6) if e>=4 and g>=7 and h>=2 else (
                ('measured','A1',5) if e>=2 and g>=5 and h>=1 else ('no-eligible',None,None))))
            expected_b= ('measured','B3',9) if e>=7 and g>=6 and h>=2 else (
                ('measured','B2',8) if e>=5 and g>=4 and h>=1 else (
                ('measured','B1',3) if e>=3 and g>=2 and h>=1 else ('no-eligible',None,None)))
            self.assertEqual(choose(A,(e,g,h)),expected_a)
            self.assertEqual(choose(B,(e,g,h)),expected_b)
    def test_heldout_does_not_select(self):
        mutated=tuple(replace(x,heldout=-777 if x.ident=='A3' else 777) for x in A)
        self.assertEqual(choose(A,(6,9,2))[1],'A3')
        self.assertEqual(choose(mutated,(6,9,2))[1:],('A3',-777))
        self.assertEqual(choose(A,(8,10,3)),('selected-not-evaluated','A4',None))
    def test_first_hit_and_multiaxis_incomparability(self):
        a=first_validation_hit(A,(7,9,2),7)
        b=first_validation_hit(B,(7,9,2),7)
        self.assertEqual((a,b),(('hit','A2',(4,7,2)),('hit','B3',(7,6,2))))
        self.assertLess(a[2][0],b[2][0])
        self.assertGreater(a[2][1],b[2][1])
        self.assertEqual(first_validation_hit(B,(7,9,2),10),('not-observed-at-budget','B3',None))
    def test_intervals(self):
        self.assertEqual(occupancy([(0,4),(1,5)]),(8,5))
        self.assertEqual(occupancy([(0,4),(4,8)]),(8,8))
        with self.assertRaises(ValueError):occupancy([(5,4)])
    def test_reject_bad_ledger_and_tie(self):
        with self.assertRaises(ValueError):choose((A[1],A[0]),(8,10,3))
        with self.assertRaises(ValueError):choose((A[0],A[0]),(8,10,3))
        with self.assertRaises(ValueError):choose(A,(8,-1,3))
        tie=(A[0],replace(A[1],validation=A[0].validation))
        self.assertEqual(choose(tie,(8,10,3))[1],'A1')
if __name__=='__main__': unittest.main()
