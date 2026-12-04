import unittest
from itertools import product
from model import cases,replay

class Verify(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),7)
        for n,a,b in rows:
            with self.subTest(case=n):
                self.assertEqual(a,b)

    def test_duplicate_grid(self):
        for a,b,c in product(range(1,5),range(1,5),range(1,5)):
            seq=[("delete","A","x")]*a+[("confirm","A","x")]*b+[("delete","A","x")]*c
            status,active,pending,receipts,effects,shared=replay(seq)
            self.assertEqual(status,["ACCEPTED"]+["PENDING"]*(a-1)+["DONE"]+["REPLAY"]*(b-1+c))
            self.assertEqual((active,pending,effects),({},{},1))
            self.assertEqual(list(receipts),["x"])
            self.assertEqual(shared,["shared-guide"])

    def test_cannot_replace_generation_with_active(self):
        self.assertEqual(replay([("register","B",None)])[0],["ORDER"])
