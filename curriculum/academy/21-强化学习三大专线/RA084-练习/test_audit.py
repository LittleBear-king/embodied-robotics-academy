from fractions import Fraction as F
from itertools import product
import unittest
from audit import (completions,demo,history_mean,measure_moments,missing_target_bounds,
                   observed_mixture,return_summaries,single_draw_estimators)


class Verify(unittest.TestCase):
    def test_wall_counts_against_floor_formula(self):
        n=0
        for a,b,t in product(range(1,5),range(1,5),range(1,9)):
            rows=completions((("F",a,8),("S",b,2)),t)
            counts=(t//a,t//b)
            self.assertEqual(len(rows),sum(counts))
            if sum(counts):
                self.assertEqual(history_mean(rows),F(8*counts[0]+2*counts[1],sum(counts)))
            n+=1
        self.assertEqual(n,128)

    def test_counterexamples(self):
        r=demo()
        self.assertEqual(r["scheduled_target_vs_wall_mean"],["5","13/2"])
        self.assertEqual(r["wall_mixture"],{"fast":"3/4","slow":"1/4"})
        self.assertEqual(r["first_three_tie_order"],["8","6"])
        self.assertEqual(r["return_transition_equal_episode_step"],["5","2","17/4"])
        self.assertEqual(r["policy_and_task_correction_raw_task_action_joint"],["3/8","1/2","11/16","5/8"])
        self.assertEqual(r["one_inclusion_HT_naive_variance"],["5","5/2","75"])
        self.assertEqual(r["slow_unseen_fixed_target"],["4","9"])

    def test_product_measure_by_direct_expectations(self):
        for a,b,c,d in product((F(1,4),F(1,2),F(3,4)),repeat=4):
            groups=((F(1,2),F(3,4),a,c,2),(F(1,2),F(1,4),b,d,4))
            expected=(F(3,2)*a+b,a+2*b,F(3,2)*c+d,c+2*d)
            self.assertEqual(measure_moments(groups),expected)

    def test_HT_exact_variance_and_mass(self):
        for q,l,h in product((F(1,4),F(1,2),F(3,4)),(0,1,4),(6,8,10)):
            m=F(l+h,2)
            naive=q*l+(1-q)*h
            var=F(l*l,4*q)+F(h*h,4*(1-q))-m*m
            self.assertEqual(single_draw_estimators((l,h),(q,1-q)),(m,naive,var))

    def test_bounds_against_all_integer_completions(self):
        seen=[(8+n)/F(2) for n in range(11)]
        self.assertEqual(missing_target_bounds(((F(1,2),8,8),(F(1,2),0,10))),(min(seen),max(seen)))

    def test_fail_closed(self):
        for fn,args in ((completions,((("x",0,0),),4)),
                        (observed_mixture,([],)),
                        (return_summaries,(((),),)),
                        (measure_moments,(((F(1,2),1,F(1,2),F(1,2),1),(F(1,2),0,F(1,2),F(1,2),1)),)),
                        (measure_moments,(((1,1,0,F(1,2),1),),)),
                        (single_draw_estimators,((1,3),(0,1)))):
            with self.assertRaises(ValueError):
                fn(*args)


if __name__=="__main__":
    unittest.main()
