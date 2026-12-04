from window import *
import unittest
class TestWindow(unittest.TestCase):
    def setUp(self):
        self.w=aperture(Interval(99,101),Interval(3,5),2,1)
        self.cover=Interval(90,120)
    def test_envelope(self):
        self.assertEqual(self.w,Interval(100,107))
        for edge in range(99,102):
            for delay in range(3,6):
                self.assertLessEqual(self.w.lo,edge+delay-2)
                self.assertGreaterEqual(self.w.hi,edge+delay+1)
    def test_touch(self):
        for t in [100,107]: self.assertEqual(classify(self.w,0,1,Interval(t,t),self.cover),'ambiguous')
    def test_unknown(self):
        for e in [None,Interval(101,108),Interval(99,106)]: 
            self.assertEqual(classify(self.w,0,1,None,e),'insufficient')
    def test_direction(self):
        self.assertEqual(classify(self.w,1,0,Interval(91,99),self.cover),'guaranteed-0')
        self.assertEqual(classify(self.w,1,0,Interval(108,110),self.cover),'guaranteed-1')
    def test_constant(self):
        self.assertEqual(classify(self.w,1,0,None,self.cover),'guaranteed-1')
    def test_invalid(self):
        with self.assertRaises(ValueError): Interval(4,3)
        with self.assertRaises(ValueError): aperture(self.w,Interval(1,2),-1,0)
        with self.assertRaises(ValueError): classify(self.w,1,1,None,self.cover)
if __name__=="__main__": unittest.main()
