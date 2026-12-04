from dataclasses import replace
from fractions import Fraction as F
from itertools import permutations
import unittest
from audit import PLAN,BASE,CAND,ROWS,MISSING,LIMIT,pairs,bounds,mean,var,cov,independent,legacy,named_event

class Audit(unittest.TestCase):
    def test_true_pairs_by_manual_table(self):
        got=pairs(PLAN,ROWS)
        self.assertEqual(got,((0,1),(2,1),(4,5),(6,7)))
        diff=[y-x for x,y in got]
        self.assertEqual((mean(diff),var(diff),cov(BASE,CAND)),(F(1,2),F(3,4),F(11,2)))
        self.assertEqual(pairs(PLAN[::-1],ROWS[::-1]),got)
    def test_covariance_identity_across_all_relabelings(self):
        for y in permutations(CAND):
            self.assertEqual(var([b-a for a,b in zip(BASE,y)]),var(BASE)+var(y)-2*cov(BASE,y))
            self.assertEqual(mean([b-a for a,b in zip(BASE,y)]),F(1,2))
        self.assertEqual(var([b-a for a,b in zip(BASE,CAND[::-1])]),F(91,4))
        self.assertEqual(var(independent(BASE,CAND)),F(47,4))
        self.assertEqual(len(independent(BASE,CAND)),16)
    def test_missing_no_silent_case_deletion(self):
        self.assertEqual(bounds(pairs(PLAN,MISSING)),(F(-3,4),F(9,4),False))
        independent_completions=[F(3+v-2,4) for v in range(LIMIT[0],LIMIT[1]+1)]
        self.assertEqual((min(independent_completions),max(independent_completions)),(F(-3,4),F(9,4)))
        self.assertEqual(mean(y-x for x,y in pairs(PLAN,MISSING) if y is not None),1)
    def test_identity_contract(self):
        for slot in (replace(ROWS[0].slot,scene='different'),replace(ROWS[0].slot,plan='v2'),replace(ROWS[0].slot,printed_seed=45)):
            with self.assertRaises(ValueError):
                pairs(PLAN,(replace(ROWS[0],slot=slot),)+ROWS[1:])
        for rows in (ROWS[:-1],ROWS+ROWS[:1],(replace(ROWS[0],score=9),)+ROWS[1:]):
            with self.assertRaises(ValueError):pairs(PLAN,rows)
    def test_same_seed_draw_order_counterexample(self):
        a=legacy(41,0); b=legacy(41,1)
        self.assertNotEqual(a,b)
        self.assertEqual(a[1:],b[:2])
    def test_semantic_channels_survive_other_draws_and_order(self):
        stream=lambda tag,k:named_event(41,'paper-task','a',tag,k)
        old={i:stream('disturbance',i) for i in range(3)}
        for i in range(4):stream('actor-noise',i)
        new={i:stream('disturbance',i) for i in reversed(range(3))}
        self.assertEqual(new,old)
        self.assertNotEqual(stream('disturbance',2),stream('actor-noise',2))
if __name__=='__main__':unittest.main()
