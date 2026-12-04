from fractions import Fraction as F
from itertools import product
from math import lcm
import unittest
from audit import (conditional_expected,demo,expected_shortfall,fixed_slot_bounds,
                   minimum_zero_trials,mixture_bounds,threshold_probability,uniform)


def hinge(values,tail):
    return min(t+sum(p*max(0,x-t) for x,p in values)/tail for t,_ in values)


def replicated_upper(values,tail):
    n=lcm(tail.denominator,*(p.denominator for _,p in values))
    seq=sorted((x for x,p in values for _ in range(int(p*n))),reverse=True)
    k=int(tail*n)
    return F(sum(seq[:k]),k)


class Verify(unittest.TestCase):
    def test_exact_demo(self):
        d=demo()
        self.assertEqual(d["baseline_candidate_means"],["1","3/4"])
        self.assertEqual(d["baseline_candidate_p_gt_2"],["0","1/8"])
        self.assertEqual(d["baseline_candidate_es_tail_quarter"],["1","3"])
        self.assertEqual(d["atom_split_es_vs_ge_vs_gt"],["36/5","20/3","12"])
        self.assertEqual(d["missing_probability_bounds"],["1/8","3/8"])
        self.assertEqual(d["missing_tail_bounds"],["7/2","10"])
        self.assertEqual(d["deployment_planned_rates"],["1/20","1/20"])
        self.assertEqual(d["deployment_if_hard_stratum_unseen"],["0","1/10"])
        self.assertEqual(d["zero_failures_n_p01_alpha05"],299)

    def test_independent_oracles_on_equal_atoms(self):
        checked=0
        for vals in product(range(4),repeat=4):
            v=uniform(vals)
            for q in (F(1,8),F(1,4),F(1,3),F(3,4),F(1)):
                got=expected_shortfall(v,q)
                self.assertEqual(got,hinge(v,q))
                self.assertEqual(got,replicated_upper(v,q))
                checked+=1
        self.assertEqual(checked,1280)

    def test_unequal_atoms_and_translation(self):
        for x,y,z in product((-1,1,7),repeat=3):
            for p in range(1,6):
                q=F(p,7)
                v=((x,F(1,2)),(y,F(1,3)),(z,F(1,6)))
                self.assertEqual(expected_shortfall(v,q),hinge(v,q))
                self.assertEqual(expected_shortfall(v,q),replicated_upper(v,q))
                self.assertEqual(expected_shortfall([(2*t+3,w) for t,w in v],q),
                                 2*expected_shortfall(v,q)+3)

    def test_every_missing_integer_completion(self):
        bounds=fixed_slot_bounds([0,4,None,3,None,0,0,0],0,10,3,F(1,4))
        rows=[]
        for a,b in product(range(11),repeat=2):
            scores=[0,4,a,3,b,0,0,0]
            rows.append((F(sum(x>3 for x in scores),len(scores)),
                         F(sum(sorted(scores)[-2:]),2)))
        self.assertEqual(len(rows),121)
        self.assertEqual(bounds,tuple((min(col),max(col)) for col in zip(*rows)))

    def test_binomial_inversion_exact_brackets(self):
        for target in (F(1,100),F(1,20),F(1,6),F(1,3)):
            for alpha in (F(1,20),F(1,10),F(1,4)):
                n=minimum_zero_trials(target,alpha)
                self.assertLessEqual((1-target)**n,alpha)
                self.assertGreater((1-target)**(n-1),alpha)

    def test_fail_closed(self):
        for fn,args in ((uniform,([],)),(expected_shortfall,([(0,1)],0)),
                        (expected_shortfall,([(1,F(1,2))],F(1,4))),
                        (conditional_expected,([(0,1)],1,True)),
                        (fixed_slot_bounds,([4],0,3,2,F(1,4))),
                        (mixture_bounds,([(F(1,2),0,1)],)),
                        (minimum_zero_trials,(1,F(1,20)))):
            with self.assertRaises(ValueError):
                fn(*args)


if __name__=="__main__":
    unittest.main()
