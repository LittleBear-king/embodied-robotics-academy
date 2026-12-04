from unittest import TestCase,main
from extrinsics import *
class T(TestCase):
    def test_manual(self):
        r=report()
        self.assertEqual(r["point_camera"],("camera",(-10,50,300)))
        self.assertEqual(r["camera_center_world"],("world",(20,40,-100)))
        self.assertEqual(r["camera_direction"],("camera",(-2,1,3)))
    def test_inverse_once(self):
        m,_=data()
        self.assertEqual(m.inverse().t,(20,40,-100))
    def test_wrong_inverse_error(self): self.assertEqual(report()["wrong_inverse_error"],(-60,-20,0))
    def test_recovery(self):
        f,_=data()
        for p in ((0,0,0),(70,50,200),(-20,80,0)):
            self.assertEqual(f.inverse().point(*f.point('world',p)),('world',p))
    def test_points_vs_directions(self):
        f,_=data()
        p=f.point('world',(1,2,3))[1];q=f.point('world',(0,0,0))[1]
        self.assertEqual(sub(p,q),f.direction('world',(1,2,3))[1])
    def test_wrong_frame(self):
        with self.assertRaisesRegex(ValueError,'source'): data()[0].point('camera',(0,0,0))
    def test_mirror(self):
        with self.assertRaisesRegex(ValueError,"rotation"): Map("w","c",((1,0,0),(0,1,0),(0,0,-1)),(1,1,1))
if __name__=="__main__": main()
