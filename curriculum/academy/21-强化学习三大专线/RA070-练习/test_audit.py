from dataclasses import replace
from fractions import Fraction as F
from itertools import product
import unittest
from audit import TRAIN,HOLD,compare,digest,population_is,learn

class Audit(unittest.TestCase):
    def test_policy_and_direct_rows(self):
        rows,gain,b,q=compare(TRAIN,HOLD)
        self.assertEqual(b,{'easy':'guard','hard':'advance'})
        self.assertEqual(q,{'easy':'advance','hard':'guard'})
        self.assertEqual(rows,[('EA',1,-6,-7),('EN',1,4,3),('HA',-5,2,7),('HN',3,2,-1)])
        self.assertEqual(gain,F(1,2))
        self.assertEqual([sum(r[i]>=0 for r in rows) for i in (1,2)],[3,3])
    def test_weight_enumeration(self):
        vals={'EA':-7,'EN':3,'HA':7,'HN':-1}
        for x in product(range(4),repeat=4):
            if not sum(x):continue
            w=dict(zip(vals,x))
            expect=F(sum(d*n for d,n in zip(vals.values(),x)),sum(x))
            self.assertEqual(compare(TRAIN,HOLD,w)[1],expect)
        self.assertEqual(compare(TRAIN,HOLD,dict(EA=3,EN=0,HA=1,HN=0))[1],F(-7,2))
    def test_digest_invariance_and_mutation(self):
        self.assertEqual(digest(TRAIN,HOLD),digest(TRAIN[::-1],HOLD[::-1]))
        mutated=(replace(TRAIN[0],reward=2),)+TRAIN[1:]
        self.assertNotEqual(digest(TRAIN,HOLD),digest(mutated,HOLD))
    def test_block_semantics(self):
        for h in (HOLD+(HOLD[0],),(replace(HOLD[0],parent=TRAIN[0].parent),)+HOLD[1:]):
            with self.assertRaises(ValueError):compare(TRAIN,h)
        for h in ((replace(HOLD[0],state='unknown'),)+HOLD[1:],):
            with self.assertRaises(ValueError):compare(TRAIN,h)
        with self.assertRaises(ValueError):learn((replace(TRAIN[0],role='holdout'),),'mode')
    def test_is_exact_expectation(self):
        r={'guard':1,'advance':3}
        for m,x in product(range(1,10),range(11)):
            mu={'guard':F(m,10),'advance':1-F(m,10)}
            pi={'guard':F(x,10),'advance':1-F(x,10)}
            self.assertEqual(population_is(mu,pi,r),F(x,10)+3*(1-F(x,10)))
    def test_is_support_and_two_world_identification(self):
        mu={'guard':1,'advance':0};pi={'guard':0,'advance':1}
        hi={'guard':1,'advance':3};lo={'guard':1,'advance':-3}
        self.assertEqual([hi[k] for k in mu if mu[k]], [lo[k] for k in mu if mu[k]])
        self.assertNotEqual(hi['advance'],lo['advance'])
        for r in (hi,lo):
            with self.assertRaises(ValueError):population_is(mu,pi,r)
if __name__=='__main__':unittest.main()
