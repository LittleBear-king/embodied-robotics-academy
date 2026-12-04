from unittest import TestCase,main
from math import radians,cos,sin
from interp import *
class T(TestCase):
    def test_counterexample(self):self.assertEqual(scalar_pair(179,-179,'1/2'),(0,-180,False))
    def test_endpoints(self):self.assertEqual([scalar_pair(179,-179,t)[1] for t in (0,1)],[179,-179])
    def test_exact_half_turn(self):self.assertEqual(scalar_pair(0,180,'1/2'),(90,-90,True))
    def test_outside(self):
        with self.assertRaises(ValueError):scalar_pair(1,2,2)
    def test_sign_flip(self):
        q=(1,0,0,0);r=(-1,0,0,0)
        self.assertEqual(slerp(q,r,.5),q)
        self.assertEqual(rotation_distance(q,r),0)
    def test_quaternion_branch(self):
        a,b=map(lambda x:radians(x/2),(179,-179))
        q,r=(cos(a),0,0,sin(a)),(cos(b),0,0,sin(b))
        self.assertAlmostEqual(rotation_distance(q,r),radians(2))
        self.assertAlmostEqual(rotation_distance(q,slerp(q,r,.5)),radians(1))
    def test_zero_quaternion(self):
        with self.assertRaises(ValueError):unit((0,0,0,0))
if __name__=="__main__":main()
