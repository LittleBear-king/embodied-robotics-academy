import unittest
from lab import *
class QuantileUnit(unittest.TestCase):
    def test_ordering_reversal(self):
        a,b=measure(A),measure(B)
        self.assertEqual((a["q_request_mean"],a["q_gap"]),(80,10))
        self.assertEqual((b["q_request_mean"],b["q_gap"]),(40,40))
    def test_p95_keeps_rank(self):
        self.assertEqual(measure(A,"19/20")["q_gap"],80)
    def test_no_gap(self):
        self.assertEqual(measure([[]]),dict(total_requests=1,measurable_requests=0,gap_count=0,
                                           q_request_mean=None,q_gap=None))
    def test_interpolation_not_assumed(self):
        self.assertEqual(q_nearest([10,20,100],"1/2"),20)
        self.assertEqual(q_nearest([10,100],"1/2"),10)
    def test_slow_outlier_hidden_in_request_mean(self):
        r=measure([[1]*8+[100]],"1")
        self.assertEqual(r["q_request_mean"],12)
        self.assertEqual(r["q_gap"],100)
    def test_negative(self):
        with self.assertRaises(ValueError):measure([[0,-1]])
    def test_permutation(self):
        self.assertEqual(measure(A),measure(A[::-1]))
if __name__=="__main__":unittest.main()
