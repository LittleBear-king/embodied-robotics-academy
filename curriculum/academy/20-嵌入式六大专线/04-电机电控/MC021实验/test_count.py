import unittest
from count import trace
class Counter(unittest.TestCase):
    def test_edge(self): self.assertEqual([p for t,p,s in trace(4,2,'edge')],[0,1,2,3])
    def test_center(self): self.assertEqual([p for t,p,s in trace(4,2,'center')],[0,1,2,3,4,3,2,1])
    def test_compare_equal(self): self.assertEqual([s for _,p,s in trace(4,2,'center') if p==2],[False,False])
    def test_counts_not_same_contract(self):
        self.assertEqual(sum(s for _,p,s in trace(4,2,'edge')),2)
        self.assertEqual(sum(s for _,p,s in trace(4,2,'center')),3)
    def test_period_marks(self): self.assertEqual([(t,p) for t,p,s in trace(4,1,'center',2) if p==0],[(0,0),(8,0)])
    def test_invalid(self):
        with self.assertRaises(ValueError): trace(4,5,'edge')
if __name__=='__main__': unittest.main()
