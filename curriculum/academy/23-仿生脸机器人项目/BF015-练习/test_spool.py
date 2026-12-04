import unittest
from spool import evaluate,replay
from fractions import Fraction as F

class CableTest(unittest.TestCase):
    mode="documented_fixed_route"
    def calc(self,u,s=3,b=4):
        return evaluate(u,s,self.mode,True,b)
    def test_unlinked_cannot_report_zero_travel(self):
        self.assertEqual(replay()["unlinked"],{"state":"spool_only","travel":None,"slack":None})
        self.assertEqual(evaluate(5,3,self.mode,False,4)["state"],"spool_only")
    def test_take_up_and_pay_out_while_slack(self):
        self.assertEqual((self.calc(-2)["slack"],self.calc(2)["slack"]),(5,1))
    def test_taut_is_not_pull(self):
        self.assertEqual(self.calc(3),{"state":"just_taut","travel":0,"slack":0})
    def test_pull_and_endstop(self):
        self.assertEqual(self.calc(5),{"state":"geometric_pull","travel":2,"slack":0})
        self.assertEqual(self.calc(7)["travel"],4)
        self.assertEqual(self.calc(8)["state"],"infeasible_rigid_assumption")
    def test_fraction_is_exact(self):
        self.assertEqual(self.calc(F(7,2))["travel"],F(1,2))
    def test_invalid_configuration(self):
        for settings in [(1,-1,4),(1,3,-1)]:
            with self.assertRaises(ValueError):
                self.calc(*settings)
