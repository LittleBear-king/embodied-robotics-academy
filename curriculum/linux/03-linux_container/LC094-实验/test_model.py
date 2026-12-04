import unittest
from itertools import combinations,permutations
from model import evaluate,load

D=load()
R=D["events"]
A=[r for r in R if r[0]==D["identity"]]

class Tests(unittest.TestCase):
    def test_fixed(self):
        for end,expected in ((4,("unknown:config",None)),(8,("unknown:business",None)),
                             (10,("unknown:business",None)),(11,("late",9))):
            self.assertEqual(evaluate(D,R,end),expected)
        self.assertEqual(evaluate(D,A[:-1]+[["paper-r2","business",9]],11),("on_time",8))
        self.assertEqual(evaluate(D,R+[A[-1]],11),("conflict",None))
        self.assertEqual(evaluate(D,A[:-1]+[["paper-r2","business",4]],11),("conflict",None))
        with self.assertRaises(ValueError):
            evaluate(D,R,False)
        with self.assertRaises(ValueError):
            evaluate(D,R+[["paper-r2","ready",True]],11)

    def test_windows(self):
        for n in range(6):
            for subset in combinations(range(5),n):
                for cutoff in range(13):
                    missing=next((row[1] for i,row in enumerate(A) if i not in subset or row[2]>=cutoff),None)
                    expected=("unknown:"+missing,None) if missing else ("late",9)
                    self.assertEqual(evaluate(D,[A[i] for i in subset],cutoff),expected)

    def test_permutations(self):
        for rows in permutations(R):
            self.assertEqual(evaluate(D,rows,11),("late",9))

if __name__=="__main__":
    unittest.main()
