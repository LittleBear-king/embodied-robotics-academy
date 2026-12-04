from unittest import TestCase,main
from rays import *
class T(TestCase):
    def test_examples(self):
        r=report()
        self.assertEqual(r["pixel_new"],["160","195"])
        self.assertEqual(r["intrinsics"],["400","450","110","150"])
        self.assertEqual(r["reference_ray"],["1/8","1/10","1"])
        self.assertEqual(r["matching_ray"],r["reference_ray"])
        self.assertEqual(r["stale_ray"],["-1/5","-3/40","1"])
    def test_depth(self):
        c=Camera(F(800),F(600),320,240)
        r=c.ray(420,300)
        self.assertEqual(c.project([9*v for v in r]),(420,300))
    def test_zero_depth(self):
        with self.assertRaises(ValueError): Camera(1,1,0,0).project((2,3,0))
    def test_negative_scale(self):
        with self.assertRaises(ValueError): Camera(1,1,0,0).crop_scale(0,0,-1,1)
    def test_principal_point_outside_allowed(self):
        self.assertEqual(Camera(2,2,1,1).crop_scale(3,3,1,1).ray(-2,-2),(0,0,1))
    def test_pure_crop(self):
        c=Camera(F(800),F(600),320,240)
        self.assertEqual(c.crop_scale(100,40,1,1),Camera(800,600,220,200))
    def test_subpixel_invariant(self):
        c=Camera(3,5,1,2); q=(F(3,4),F(11,8));s=(F(2,3),F(4,7))
        z=tuple((v-1)*a for a,v in zip(s,q))
        self.assertEqual(c.crop_scale(1,1,*s).ray(*z),c.ray(*q))
if __name__=="__main__": main()
