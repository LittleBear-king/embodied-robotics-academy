import unittest
from lab import F,State,update
class EmptyBatches(unittest.TestCase):
    def test_no_data_no_change(self):
        s=update(State(),[[[]],[[]]])
        self.assertEqual((s.w,s.velocity,s.step,s.seen),(2,1,7,2))
    def test_zero_gradient_not_skip(self):
        s=update(State(),[[[]],[[]]],True)
        self.assertEqual((s.w,s.velocity,s.step),(F(193,100),F(1,2),8))
    def test_nonempty_zero_gradient(self):
        s=update(State(),[[[1,3]]])
        self.assertEqual(s.trace,[(2,'0',True)])
    def test_zero_locally(self):
        s=update(State(),[[[],[]],[[0]]])
        self.assertEqual(s.trace,[(1,'2',True)])
    def test_exact_gradient(self):
        s=update(State(),[[[],[1,3]],[[],[0]]])
        self.assertEqual(s.velocity,F(7,6)); self.assertEqual(s.w,F(559,300))
    def test_partition_invariance(self):
        for w in [[[[1,3,0]]],[[[1],[],[3,0]]],[[],[[],[1]],[[3],[0]]]]:
            s=update(State(),w); self.assertEqual(s.w,F(559,300))
    def test_two_windows(self):
        a=State();update(a,[[[]]]); update(a,[[[0]]])
        b=State();update(b,[[[0]]])
        self.assertEqual((a.w,a.velocity,a.step),(b.w,b.velocity,b.step))
if __name__=='__main__':unittest.main()
