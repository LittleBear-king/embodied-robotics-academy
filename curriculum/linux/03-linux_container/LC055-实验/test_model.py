from itertools import product
import unittest
from model import load,replay


class Cases(unittest.TestCase):
    def test_fixed(self):
        for f in load():
            with self.subTest(case=f["name"]):
                r=replay(f)
                self.assertEqual([r["final"],[x[-1] for x in r["ledger"] if x[5]=="schedule"],
                                  [x[0] for x in r["ledger"] if x[5]=="request"],r["requests"]],f["expected"])

    def test_stability_grid(self):
        for lengths in product(range(7),repeat=4):
            t=0
            rows=[]
            due=[]
            n=0
            reference=(2,4,8,8)
            for i,length in enumerate(lengths,1):
                t+=length
                rows.append([t,"exit",i])
                if length>=5:
                    n=0
                t+=reference[n]
                due.append(t)
                n+=1
                rows += [[t-1,"tick"],[t,"tick"],[t,"receipt",i+1]]
            got=replay(dict(rows=rows))
            self.assertEqual([x[0] for x in got["ledger"] if x[5]=="request"],due)
            self.assertEqual(got["final"],"running")

    def test_unknown_not_confirmed(self):
        r=replay(load()[2])
        self.assertEqual([x[4:6] for x in r["ledger"][2:7]],
                         [["unknown","request"],["unknown","hold"],["unknown","ignore-receipt"],
                          ["unknown","hold"],["equal","confirm"]])

if __name__=="__main__":
    unittest.main()
