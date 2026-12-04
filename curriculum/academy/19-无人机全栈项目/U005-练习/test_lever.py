from unittest import TestCase,main
from lever import *
class Cases(TestCase):
    def test_east(self): self.assertEqual(probe(P,L,'east'),(550,840,590))
    def test_north(self): self.assertEqual(probe(P,L,'north'),(560,750,590))
    def test_west(self): self.assertEqual(probe(P,L,'west'),(650,760,590))
    def test_raised(self): self.assertEqual(probe(P,L,'raised'),(510,840,450))
    def test_inverse(self):
        for k in R: self.assertEqual(reference(probe(P,L,k),L,k),P)
    def test_zero_arm(self):
        for k in R: self.assertEqual(probe(P,(0,0,0),k),P)
    def test_pure_axis(self):
        self.assertEqual(rotate((0,0,90),'west'),(0,0,90))
        self.assertNotEqual(rotate((0,0,90),'raised'),(0,0,90))
    def test_cancel(self):
        self.assertEqual(demo()['opposite_horizontal_mean_mm'],(600,800,590))
        self.assertEqual(demo()['frozen_minus_truth_mm']['north'],(-10,90,0))
    def test_invalid(self):
        for p,l,k in ((P,L,'typo'),(P,(1,2,True),'east'),((1,2),L,'east')):
            with self.assertRaises(ValueError): probe(p,l,k)
if __name__=='__main__': main()
