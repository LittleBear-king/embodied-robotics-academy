from fractions import Fraction as F
from itertools import product
import unittest
from audit import analytic, cg, Hprod, G, DELTA, P, dot, exact_kl_bounds, decision, try_steps, occupancy_counterexample

class Test(unittest.TestCase):
    def test_analytic_and_cg(self):
        self.assertEqual(analytic(),(F(1,10),F(-1,25)))
        self.assertEqual(Hprod(analytic()),G)
        x,residual=cg(Hprod,G,2)
        self.assertEqual(x,analytic())
        self.assertGreater(residual[0],0)
        self.assertEqual(residual[-1],0)
        self.assertEqual(dot(x,Hprod(x))/2,DELTA)
        self.assertEqual(dot(G,x),2*DELTA)
    def test_weighted_cauchy_on_grid(self):
        for i,j in product(range(-10,11),repeat=2):
            d=(F(i,100),F(j,100))
            budget=d[0]**2+F(100,19)*d[1]**2
            gain=d[0]/5-F(8,19)*d[1]
            if budget<=F(7,380):
                self.assertLessEqual(gain,F(7,190))
    def test_rational_log_witnesses(self):
        l,u=exact_kl_bounds((F(1,10),-F(1,25)))
        self.assertTrue(F(30,1000)<l<=u<F(32,1000))
        hl,hu=exact_kl_bounds((F(1,20),-F(1,50)))
        self.assertTrue(F(51,10000)<hl<=hu<F(59,10000))
    def test_three_negative_states(self):
        self.assertEqual(decision((F(0),F(-1,20)))[0],"invalid-domain")
        self.assertEqual(decision((F(0),F(0)))[0],"no-surrogate-improvement")
        self.assertEqual(decision(analytic(),F(31,1000),1)[0],"undecided-kl")
    def test_line_search(self):
        self.assertEqual([(a,t) for a,t,_ in try_steps(analytic(),(F(1),F(1,2),F(1,4)))],
          [(F(1),"reject-kl"),(F(1,2),"accept")])
        self.assertFalse(any(t=="accept" for _,t,_ in try_steps(analytic(),(F(1),F(1,2)),F(1,1000))))
    def test_visitation_by_path_enumeration(self):
        self.assertEqual(occupancy_counterexample(),(F(1,200),F(-1,200),F(-1,100)))
        totals=[]
        for alpha,beta in [(F(1,2),F(1,2)),(F(7,10),F(9,20))]:
            paths=((1-alpha,F(7,20)),(alpha*beta,1),(alpha*(1-beta),0))
            self.assertEqual(sum(p for p,_ in paths),1)
            totals.append(sum(p*v for p,v in paths))
        self.assertEqual(totals,[F(17,40),F(21,50)])
if __name__=='__main__':unittest.main()
