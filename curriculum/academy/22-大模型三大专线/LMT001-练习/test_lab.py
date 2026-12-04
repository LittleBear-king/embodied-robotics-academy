import itertools, unittest
from fractions import Fraction as Q
from lab import *
class Checks(unittest.TestCase):
    def test_exact_numbers(self):
        self.assertEqual(ledger(A),(1,1,Q(-1,2)));self.assertEqual(ledger(B),(4,1,Q(1)))
        self.assertEqual(combine([A,B]),Q(1,10));self.assertEqual(naive([A,B]),Q(-1,8))
    def test_descent(self):
        old = objective([A,B],0); self.assertLess(objective([A,B],-.1),old)
        self.assertGreater(objective([A,B],.125),old)
    def test_finite_difference(self):
        e=1e-5
        self.assertAlmostEqual((objective([A,B],e)-objective([A,B],-e))/(2*e),.1,places=9)
    def test_all_contiguous_partitions(self):
        seq=[1,1,0,0,0]
        for flags in itertools.product([False, True], repeat=4):
            groups=[[seq[0]]]
            for cut,value in zip(flags,seq[1:]):
                if cut:groups.append([])
                groups[-1].append(value)
            self.assertEqual(combine(groups),Q(1,10))
    def test_empty_and_padding(self):
        self.assertEqual(combine([[MASK],A,[],B]),Q(1,10))
        with self.assertRaises(ValueError):combine([[MASK],[]])
        with self.assertRaises(ValueError):naive([[MASK],A])
    def test_reduction(self):
        self.assertEqual(fake_mean_reducer([[A],[B],[[]]]),Q(1,10))
        with self.assertRaises(ValueError):fake_mean_reducer([[],[]])
    def test_invalid_labels(self):
        for v in [2,False,None,0.0]:
            with self.assertRaises(ValueError):ledger([v])
    def test_shift_document_boundaries(self):
        # Last logit of document one does not supervise first token of document two.
        docs=[[1,0],[1,0,1]]
        local=[shifted(d,[True]*len(d)) for d in docs]
        joined=shifted(docs[0]+docs[1],[True]*5)
        self.assertEqual(sum(ledger(x)[0] for x in local),3)
        self.assertEqual(ledger(joined)[0],4)
        self.assertNotEqual(combine(local),combine([joined]))
    def test_mask_alignment(self):
        self.assertEqual(shifted([0,0,1,0],[False,False,True,True]),[MASK,1,0])
        with self.assertRaises(ValueError):shifted([0,1],[True])
    def test_equal_length_and_duplicate(self):
        self.assertEqual(naive([[1,0],[0,0]]),combine([[1,0],[0,0]]))
        self.assertEqual(combine([A,B,A,B]),combine([A,B]))
if __name__=='__main__':unittest.main()
