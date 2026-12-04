import unittest
from itertools import product
from model import GATES, fixture, verify

class TestCapstone(unittest.TestCase):
    def test_join_grid(self):
        f=fixture()
        for vector in product(range(3),repeat=9):
            rows=[]
            for mode,row in zip(vector,f["rows"]):
                if mode:
                    rows.append(row if mode==1 else [row[0],row[1][:-1]+["round-1"],*row[2:]])
            expected=("reject" if 2 in vector else "hold" if 0 in vector else "accept",
                      dict(zip(GATES,[("missing","pass","foreign")[i] for i in vector])))
            self.assertEqual(verify(f["key"],rows[::-1]),expected)

    def test_negative_payloads(self):
        f=fixture()
        replacements=(["artifact-A","config-B"],["staged","done"],[7,8],[1,4],
                      [4,5,5,7,8],[6,9,9],["cold","warm",10,10],
                      [["worker"],["screen","worker"],["worker"]],["absent","pending","keep","keep"])
        for i,payload in enumerate(replacements):
            rows=f["rows"][:]
            rows[i]=[*rows[i][:3],payload]
            v,s=verify(f["key"],rows)
            self.assertEqual((v,s[GATES[i]]),("reject","negative"))
        rows=f["rows"][:]
        rows[4]=[*rows[4][:2],4,rows[4][3]]
        self.assertEqual(verify(f["key"],rows)[1]["recovery"],"sequence")
        with self.assertRaises(ValueError):
            verify(f["key"],rows + rows[:1])
