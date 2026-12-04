import unittest
from period import trace,table
class Tests(unittest.TestCase):
    def test_steady(self):
        self.assertEqual([r[5] for r in trace(12,4,4,[0]*4)],[12]*4)
    def test_same_delay_different_capacity(self):
        self.assertEqual(list(trace(8,4,4,[0,5]))[-1],(1,5,9,8,0,0,13,'underrun'))
        self.assertEqual(list(trace(12,4,4,[0,5]))[-1],(1,5,9,9,4,7,13,'ok'))
    def test_empty_alone_is_not_underrun(self):
        self.assertEqual(list(trace(8,4,1,[4]))[0][3:],(8,1,1,8,'ok'))
    def test_repeated_underfill(self):
        rows=list(trace(12,4,3,[0]*12))
        self.assertEqual(rows[-2][5],3)
        self.assertEqual((len(rows),rows[-1][-1]),(10,'underrun'))
    def test_cap_refill(self):self.assertEqual(list(trace(12,4,10,[0]))[0][4],4)
    def test_wait_is_nonnegative(self):
        with self.assertRaises(ValueError):list(trace(12,4,4,[-1]))
    def test_table(self):self.assertEqual(len(list(table())),20)
if __name__=='__main__':unittest.main()
