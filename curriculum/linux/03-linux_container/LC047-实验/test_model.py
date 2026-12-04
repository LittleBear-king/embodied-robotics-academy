import itertools
import unittest
from model import replay,cases

class Verify(unittest.TestCase):
    def test_receipts(self):
        r=list(cases())
        self.assertEqual(len(r),8)
        for n,a,b in r:
            with self.subTest(case=n):
                self.assertEqual(a,b)

    def test_smaller_cut_and_no_early_admission(self):
        for leaf,parent in itertools.product(range(1,10),repeat=2):
            core=[("request","g1",leaf),("apply","g1","ok"),("observe","g1",leaf)]
            result=replay(parent,core)
            self.assertEqual(result[2][1],sorted((parent,leaf))[0])
            self.assertIsNone(result[3])
            for i in range(3):
                self.assertEqual(replay(parent,core[:i]+[("start","g1",None)])[0][-1][1],"ORDER")

    def test_permutations(self):
        core=[("request","g1",5),("apply","g1","ok"),
              ("observe","g1",5),("start","g1",None)]
        for seq in itertools.permutations(core):
            result=replay(7,seq)
            self.assertEqual(result[0][-1][0]=="RUNNING",list(seq)==core)
