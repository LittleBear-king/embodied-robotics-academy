import unittest
from frames import Pose,chain,RO,mv,tr,I,mm,lift
class Frames(unittest.TestCase):
    def v(self,a,b):
        for x,y in zip(a,b):self.assertAlmostEqual(x,y,places=10)
    def test_right(self):self.v(mv(RO,(1,0,0)),(0,-1,0))
    def test_down(self):self.v(mv(RO,(0,1,0)),(0,0,-1))
    def test_forward(self):self.v(mv(RO,(0,0,1)),(1,0,0))
    def test_point(self):self.v(chain(0).point(lift(400,240,1)),(1.03,-.2,.25))
    def test_axis_depth(self):
        with self.assertRaises(ValueError):lift(400,240,0)
    def test_origin(self):self.v(chain(30).point((0,0,0)),chain(30).t)
    def test_direction(self):self.v(chain(0).direction((.2,0,1)),(1,-.2,0))
    def test_wrong_transpose(self):
        p=lift(400,240,1);self.v(mv(tr(RO),p),(0,-1,.2))
        self.assertNotEqual(mv(tr(RO),p),mv(RO,p))
    def test_pose_inverse(self):
        h=chain(30);p=(.25,.1,1.4);self.v(h.inverse().point(h.point(p)),p)
    def test_rotation_only_roundtrip(self):self.assertEqual(mm(tr(RO),RO),I)
    def test_chain(self):
        with self.assertRaises(ValueError):chain(30).compose(chain(0))
    def test_displacement(self):
        h=chain(30);p=h.point((0,0,1));q=h.point((.2,0,1))
        self.v(tuple(y-x for x,y in zip(p,q)),h.direction((.2,0,0)))
if __name__=='__main__':unittest.main()
