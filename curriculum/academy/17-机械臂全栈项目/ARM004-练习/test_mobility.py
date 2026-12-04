import unittest
from math import pi
from mobility import solve,fk,wrap,planar_det
class TestMobility(unittest.TestCase):
    def test_xy(self):
        for q in solve((.15,.04,None)):
            x,y,_=fk(q)
            self.assertAlmostEqual(x,.15); self.assertAlmostEqual(y,.04)
        self.assertEqual(len(solve((.15,.04,None))),2)
    def test_pose(self):
        self.assertEqual(solve((.15,.04,0)),[])
        qs=solve((.15,.04,0),True)
        self.assertEqual(len(qs),2)
        for q in qs: self.assertAlmostEqual(fk(q)[2],0)
    def test_wrist_limit(self): self.assertEqual(solve((.15,.04,0),True,.1),[])
    def test_outside(self):
        for x in [.01,.24]:
            self.assertEqual(solve((x,0,None),True),[])
    def test_singular(self):
        qs=solve((.21,0,0),True)
        self.assertEqual(len(qs),1)
        self.assertAlmostEqual(planar_det(qs[0]),0)
    def test_angle_mod(self): self.assertAlmostEqual(wrap(2*pi),0)
