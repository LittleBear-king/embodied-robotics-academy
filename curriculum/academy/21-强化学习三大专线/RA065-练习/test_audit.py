import unittest
from fractions import Fraction as Q
from itertools import product
from audit import P,R,ETA,sgd,grad,loss,after,clip,estimate_decrease,bernoulli,momentum,norm_sq

class Test(unittest.TestCase):
    def test_shallow_steep(self):
        for x,target in ((P,Q(51,8)),(R,Q(-21,8))):
            move=sgd(x,ETA)
            self.assertEqual(norm_sq(grad(x)),25)
            self.assertEqual(norm_sq(move),Q(9,4))
            self.assertEqual(loss(x)-loss(after(x,move)),target)
    def test_actual_vs_direction_expansion(self):
        # Direct algebraic polynomial for every x and signed displacement.
        for a,b,c,d in product(range(-2,3),repeat=4):
            self.assertEqual(estimate_decrease((a,b),(c,d)),
                Q(a*a+9*b*b-(a+c)**2-9*(b+d)**2,2))
    def test_axis_step_thresholds(self):
        for x,h in ((P,1),(R,9)):
            for scale in (Q(1,2),Q(1),Q(3,2)):
                move=sgd(x,scale*Q(2,h))
                self.assertEqual(loss(x)-loss(after(x,move)),loss(x)*(1-(1-2*scale)**2))
    def test_clipping(self):
        self.assertEqual(clip((Q(3),Q(4)),Q(2)),(Q(6,5),Q(8,5)))
        self.assertEqual(clip((Q(0),Q(0)),Q(2)),(0,0))
        self.assertEqual(clip((Q(3),Q(4)),Q(5)),(3,4))
        with self.assertRaises(ValueError):
            clip((Q(3),Q(4)),Q(0))
        self.assertEqual(estimate_decrease(R,sgd(R,ETA,Q(3))),Q(171,200))
    def test_bernoulli_independent_table(self):
        self.assertEqual(bernoulli(Q(1,2),Q(3,5)),(Q(6,5),Q(4,5),Q(1,10),Q(1,25)))
        self.assertEqual(bernoulli(Q(1,10),Q(1,5)),(2,Q(8,9),Q(1,10),Q(1,9)))
        with self.assertRaises(ValueError):
            bernoulli(Q(0),Q(1,2))
    def test_momentum_switch(self):
        self.assertEqual(momentum((Q(0),Q(0)),(Q(3),Q(4)),Q(1,5),Q(1,2)),(Q(-3,10),Q(-2,5)))
        self.assertEqual(momentum((Q(3),Q(4)),(Q(-6),Q(-8)),Q(1,5),Q(1,2)),(0,0))
if __name__=='__main__':
    unittest.main()
