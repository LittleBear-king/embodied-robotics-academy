import unittest
from chroma import MODES,Y,CB,CR,shrink,restore,measured_luma,table
class Tests(unittest.TestCase):
    def test_counts(self):
        for m,n in [('444',48),('422',32),('420',24)]:
            self.assertEqual(sum(len(r) for p in measured_luma(Y,CB,CR,m) for r in p),n)
    def test_axis_specific(self):
        pattern=[[20,20],[220,220]]
        self.assertEqual(shrink(pattern,'422'),[[20],[220]])
        self.assertEqual(shrink(pattern,'420'),[[120]])
    def test_loss_not_invertible(self):
        a,b=[[20,220],[220,20]],[[120,120],[120,120]]
        self.assertEqual(shrink(a,'420'),shrink(b,'420'))
        self.assertNotEqual(restore(shrink(a,'420'),'420'),a)
    def test_constant_is_preserved(self):
        for m in MODES:self.assertEqual(restore(shrink([[128,128],[128,128]],m),m),
                                         [[128,128],[128,128]])
    def test_luma_untouched(self):
        for m in MODES:self.assertEqual(measured_luma(Y,CB,CR,m)[0],Y)
    def test_rounding(self):self.assertEqual(shrink([[100,101]],'422'),[[101]])
    def test_reject_ambiguous_shape(self):
        with self.assertRaises(ValueError):shrink([[1,2,3]],'422')
        with self.assertRaises(ValueError):measured_luma(Y,[[1]],CR,'420')
    def test_count_rows(self):self.assertEqual(len(list(table())),105)
if __name__=='__main__':unittest.main()
