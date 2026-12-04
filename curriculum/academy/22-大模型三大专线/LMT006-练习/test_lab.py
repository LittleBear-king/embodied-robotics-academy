import unittest
from lab import matrix,extra_edges,dependencies,readout
class Isolation(unittest.TestCase):
    def setUp(self):
        self.good=matrix([0,0,1,1,1]);self.bad=matrix([0,0,1,1,1],(2,1))
    def test_exact_wrong_edge(self):
        self.assertEqual(extra_edges(self.bad,self.good),[(2,1)])
    def test_nonempty_shape(self):
        with self.assertRaises(ValueError): extra_edges([[True]],self.good)
    def test_one_vs_two_layers(self):
        self.assertNotIn(1,dependencies([self.bad],5)[4])
        self.assertIn(1,dependencies([self.bad,self.good],5)[4])
    def test_no_first_doc_at_last_position(self):
        self.assertEqual(readout([self.good,self.good],[0,3,0,0,0])[4],0)
        self.assertEqual(readout([self.bad,self.good],[0,3,0,0,0])[4],3)
    def test_reverse_order_not_same(self):
        self.assertNotIn(1,dependencies([self.good,self.bad],5)[4])
    def test_future_boundary(self):
        self.assertEqual(extra_edges(matrix([0,0,1,1,1],(0,4)),self.good),[(0,4)])
    def test_all_binary_assignments(self):
        from itertools import product
        for ids in product(range(2),repeat=5):
            g=matrix(ids)
            for i,ancestors in enumerate(dependencies([g]*3,5)):
                self.assertEqual(ancestors,[j for j in range(i+1) if ids[i]==ids[j]])
if __name__=='__main__': unittest.main()
