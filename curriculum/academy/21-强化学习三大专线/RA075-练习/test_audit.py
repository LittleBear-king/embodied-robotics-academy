from collections import defaultdict
from fractions import Fraction as F
from itertools import product
from math import comb
import unittest
from audit import (fixed_task_mean, groups_mean, law, paired_mean, quantile,
                   report, stratified_paired_iqm, two_stage_task_mean)


def convolution(left,right):
    out=defaultdict(F)
    for a,pa in left.items():
        for b,pb in right.items():
            out[a+b]+=pa*pb
    return dict(out)


def binomial_average(n,lo,hi):
    return {F((n-k)*lo+k*hi,n):F(comb(n,k),2**n) for k in range(n+1)}


class Verify(unittest.TestCase):
    def test_group_replication(self):
        expected=binomial_average(2,0,8)
        self.assertEqual(groups_mean(((0,)*4,(8,)*4)),expected)
        self.assertEqual(groups_mean(((0,),(8,))),expected)
        self.assertEqual(report()["runs_whole"]["variance"],"8")
        self.assertEqual(report()["rows_wrong"]["variance"],"2")
        rows=binomial_average(8,0,8)
        self.assertEqual([quantile(rows,p) for p in (F(1,10),F(9,10))],[2,6])

    def test_pairing_bidirectional_variance_error(self):
        self.assertEqual(paired_mean((0,10),(1,11),True),{1:F(1)})
        self.assertEqual(paired_mean((0,10),(1,11),False),
                         {k:F(n,16) for k,n in zip((-9,-4,1,6,11),(1,4,6,4,1))})
        self.assertEqual(paired_mean((0,10),(10,0),True),binomial_average(2,-10,10))
        self.assertEqual(report()["matched_opposed"]["variance"],"50")
        self.assertEqual(report()["unmatched_opposed"]["variance"],"25")

    def test_fixed_and_two_stage_by_convolution(self):
        tasks=((0,2),(6,10))
        left={x/2:p for x,p in binomial_average(2,*tasks[0]).items()}
        right={x/2:p for x,p in binomial_average(2,*tasks[1]).items()}
        self.assertEqual(fixed_task_mean(tasks),convolution(left,right))
        mixture=defaultdict(F)
        for cell in (left,right):
            for x,p in cell.items():
                mixture[x]+=p/2
        self.assertEqual(two_stage_task_mean(tasks),convolution(mixture,mixture))
        self.assertEqual(report()["fixed_tasks"]["variance"],"5/8")
        self.assertEqual(report()["task_superpopulation"]["variance"],"27/4")

    def test_iqm_independent_hand_cells_with_binomial_multiplicities(self):
        blocks=(((0,1),(4,1)),((5,7),(8,20)))
        marginal=[[F(3,2),F(3,2),F(13,2)],[F(-1,2),F(-1,2),F(9,2)],[F(-1,2),F(-1,2),F(9,2)]]
        paired=[[F(3,2),F(3,2),F(13,2)],[F(3,2),F(3,2),F(13,2)],
                [F(-1,2),F(-1,2),F(9,2)]]
        for observed,table in ((True,marginal),(False,paired)):
            exact=defaultdict(F)
            for i,j in product(range(3),repeat=2):
                exact[F(table[i][j])]+=F(comb(2,i)*comb(2,j),16)
            self.assertEqual(stratified_paired_iqm(blocks,observed),dict(exact))

    def test_analytic_pair_variance_grid(self):
        for a0,a1,b0,b1 in product((-3,0,2),repeat=4):
            a,b=(a0,a1),(b0,b1)
            for matched in (True,False):
                d=paired_mean(a,b,matched)
                m=F(b0+b1-a0-a1,2)
                z,w=a1-a0,b1-b0
                expected=F((w-z)**2 if matched else w*w+z*z,8)
                self.assertEqual(sum((x-m)**2*p for x,p in d.items()),expected)
                self.assertEqual(sum(d.values()),1)

    def test_exact_percentile_coverage_is_not_nominal(self):
        for p in (F(1,8),F(1,4),F(1,2),F(3,4),F(7,8)):
            total=F(0)
            for i,j in product((0,1),repeat=2):
                sampled = law(F(x+y,2) for x,y in product((i,j),repeat=2))
                lo,hi=(quantile(sampled,q) for q in (F(1,10),F(9,10)))
                if lo <= p <= hi:
                    total+=(p**(i+j))*((1-p)**(2-i-j))
            self.assertEqual(total,2*p*(1-p))
            self.assertLessEqual(total,F(1,2))

    def test_fail_closed(self):
        for fn,args in ((groups_mean,(((),),)),(paired_mean,((1,),(),True)),
                        (fixed_task_mean,(((1,),()),)),(two_stage_task_mean,(((1,),(2,3)),)),
                        (quantile,({},F(1,2))),
                        (quantile,({1:F(1)},0)),(law,([],))):
            with self.assertRaises(ValueError):
                fn(*args)


if __name__=="__main__":
    unittest.main()
