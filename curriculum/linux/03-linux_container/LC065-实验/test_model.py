from itertools import product,permutations
import unittest
from model import check,candidate_names,examples,load


class Checks(unittest.TestCase):
    def test_fixed(self):
        for f,s in examples():
            with self.subTest(case=f["name"]):
                r=check(s,f["query"])
                self.assertEqual([r["end"],r["trace"]],f["expect"])

    def test_candidate_order(self):
        for n,d in product(range(4),range(5)):
            labels=["x"]*(n+1)
            name=".".join(labels)
            raw=name+"."
            expanded=name+".x.test."
            self.assertEqual(candidate_names(name,["x.test","x.test."],d),
                             [raw,expanded] if n>=d else [expanded,raw])
            self.assertEqual(candidate_names(raw,["x.test"],d),[raw])

    def test_order_irrelevant(self):
        s=load()["base"]
        for first in permutations(s["answers"][:5]):
            t={**s,"answers":list(first)+s["answers"][5:]}
            self.assertEqual(check(t,["hall",8,"card","A"])["end"],"answer")


if __name__=="__main__":
    unittest.main()
