import unittest
from lab import *
class Estimands(unittest.TestCase):
    def test_minima(self):
        self.assertEqual(estimand([[0],[2,2,2]],"token"),F(3,2))
        self.assertEqual(estimand([[0],[2,2,2]],"sample"),1)
    def test_reversed_gradient(self):
        s=[[0],[2,2,2]]
        self.assertEqual(gradient(s,"token",F(5,4)),F(-1,4))
        self.assertEqual(gradient(s,"sample",F(5,4)),F(1,4))
    def test_empty(self):
        for k in ("token","sample"):
            self.assertIsNone(estimand([[],[]],k))
            self.assertEqual(estimand([[],[2]],k),2)
    def test_boundaries_define_sample(self):
        a=[[0],[2,2,2]]; b=[[0],[2],[2,2]]
        self.assertEqual(estimand(a,"token"),estimand(b,"token"))
        self.assertNotEqual(estimand(a,"sample"),estimand(b,"sample"))
    def test_self_normalization_bias(self):
        self.assertEqual(finite_ratio([[[0]],[[2,2,2]]]),1)
        self.assertEqual(estimand([[0],[2,2,2]],"token"),F(3,2))
    def test_equal_length(self):
        for a in (0,1,2):
            s=[[a,4],[3,2]]
            self.assertEqual(estimand(s,"sample"),estimand(s,"token"))
if __name__=="__main__": unittest.main()
