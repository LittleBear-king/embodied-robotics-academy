import unittest
from itertools import product
from model import load,baseline,audit,recover

D=load()
R=baseline(D)

class Tests(unittest.TestCase):
    def test_fixed(self):
        self.assertEqual(audit(D,R),("paper_ready",()))
        old=[row[:] for row in R]
        for name,gate,key in D["faults"]:
            rows=[[g,p,key if g==gate else k,r] for g,p,k,r in R]
            reason=("blocked",(gate+":unproven",))
            self.assertEqual(recover(D,rows,R),(reason,"paper_recovery"))
            self.assertEqual(recover(D,rows,rows),(reason,"unproven"))
        self.assertEqual(audit(D,R+[R[0]]),("blocked",("LC081:conflict",)))
        self.assertEqual(audit(D,R[1:]+[["LC081",D["policy"],D["now"],"failed"]]),
                         ("blocked",("LC081:denied",)))
        clean_with_history = R+[["LC081","old-policy",D["now"],"different"]]
        self.assertEqual(audit(D,clean_with_history),audit(D,old))
        self.assertEqual(audit(dict(D,accepted_image="paper-release-a"),R),("deny:target",()))
        with self.assertRaises(ValueError):
            audit(D,[["LC081",D["policy"],["a","b","c",True],"yes"]])
    def test_matrix(self):
        for flags in product((False,True),repeat=9):
            rows=[row if on else [row[0],"foreign-policy",row[2],row[3]]
                  for row,on in zip(R,flags)]
            expected=tuple(row[0]+":unproven" for row,on in zip(R,flags) if not on)
            wanted=("blocked",expected) if expected else ("paper_ready",())
            self.assertEqual(audit(D,rows),wanted)
            self.assertEqual(audit(D,rows[::-1]),wanted)

if __name__=="__main__":
    unittest.main()
