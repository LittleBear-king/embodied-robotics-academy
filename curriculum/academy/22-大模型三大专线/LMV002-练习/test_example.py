from unittest import TestCase,main
from example import *
class T(TestCase):
    def test_plain(self):
        r=analyze(CASES)
        self.assertEqual([x['integration_ms'] for x in r],[4]*4)
        self.assertEqual([x['receive_gap_ms'] for x in r],[None,15,0,20])
        self.assertEqual([x['earlier_exposure_start'] for x in r],[False,False,True,False])
        self.assertTrue(all(x['after_end_delay_ms'] is None for x in r))
    def test_ambiguity(self):
        for m,d in ((100,[36,21,36,None]),(110,[26,11,26,None])):
            self.assertEqual([x['after_end_delay_ms'] for x in analyze(CASES,{'camera-a':m})],d)
    def test_bad_offset(self):
        with self.assertRaises(ValueError): analyze(CASES,{'camera-a':200})
    def test_receive_decrease(self):
        with self.assertRaises(ValueError): analyze([CASES[1],CASES[0]])
    def test_epoch_independent(self):
        self.assertFalse(analyze(CASES)[3]['earlier_exposure_start'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): analyze(CASES+CASES[-1:])
    def test_exposure_negative(self):
        with self.assertRaises(ValueError): analyze([("x","e",4,3,100)])
if __name__=="__main__": main()
