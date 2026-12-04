import unittest
from lab import *

class Tail(unittest.TestCase):
    def test_parameter_changes(self):
        self.assertEqual(run(0,[0,0,0,0,4],4,policy="actual")[0],F(2,5))
        self.assertEqual(run(0,[0,0,0,0,4],4,policy="fixed")[0],F(1,10))
    def test_drop_and_carry(self):
        self.assertEqual(run(0,[4],4,policy="drop")[2],[])
        self.assertEqual(run(0,[4],4,policy="carry")[2],[4])
    def test_carry_fills_next_batch(self):
        _,_,p=run(0,[4],4,policy="carry")
        self.assertEqual(run(0,[0,0,0],4,policy="carry",incoming=p)[0],F(1,10))
    def test_fixed_full_same(self):
        self.assertEqual(run(1,range(8),4),run(1,range(8),4,policy="fixed"))
    def test_fixed_tail_scaled_actual_sgd(self):
        w=F(3,7); ys=[1,9]; B=5; eta=F(1,3)
        self.assertEqual(run(w,ys,B,eta,"fixed")[0],run(w,ys,B,eta*len(ys)/B)[0])
    def test_tail_only_dataset_drop(self):
        self.assertEqual(run(2,[8,9],4,policy="drop")[0],2)
    def test_empty(self):
        self.assertEqual(run(2,[],4),(F(2),[],[]))
if __name__=="__main__":unittest.main()
