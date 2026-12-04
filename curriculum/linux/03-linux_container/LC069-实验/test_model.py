from itertools import permutations,product
import unittest
from model import load,examples,verify


class Cases(unittest.TestCase):
    def test_fixed(self):
        for f,c in examples():
            self.assertEqual(verify(c),f["expect"],f["name"])

    def test_presence_grid(self):
        f=load()["base"]
        for bits in product((False,True),repeat=4):
            c={**f,"after":[r for r,k in zip(f["before"],bits) if k]}
            expected="unreleased" if bits[0] else (
                "verified" if all(bits[1:]) else "retention-failed")
            self.assertEqual(verify(c),expected)

    def test_receipt_orders(self):
        f=load()["base"]
        for old,new in product(permutations(f["old"]),permutations(f["new"])):
            self.assertEqual(verify({**f,"old":old,"new":new}),"verified")


if __name__=="__main__":
    unittest.main()
