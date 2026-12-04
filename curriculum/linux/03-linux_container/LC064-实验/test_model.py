from itertools import product, permutations
import unittest

from model import inspect, examples,load


class Checks(unittest.TestCase):
    def test_fixed(self):
        for f,s in examples():
            with self.subTest(case=f["name"]):
                self.assertEqual(inspect(s,f["query"]),f["expect"])

    def test_matrix(self):
        for maps,pol,serv in product(range(3),range(4),range(4)):
            s={"mappings":[[8,"inner","stream",4100,"cards",700]]*maps,
               "policy":[[8,"staff","inner","stream",4100,"cards",700,p]
                         for p in ([],["allow"],["deny"],["allow","deny"])[pol]],
               "service":[[8,"cards","stream",700,a] for a in
                          ([],["ready"],["closed"],["ready","closed"])[serv]]}
            issues = {10:"mapping-missing",12:"mapping-conflict",
                      20:"policy-unknown",22:"denied",23:"policy-conflict",
                      30:"service-unknown",31:"candidate",32:"service-closed",33:"service-conflict"}
            marks = [10+maps,20+pol,30+serv]
            self.assertEqual(inspect(s,[8,"staff","inner","stream",4100])[0],
                             issues[next(i for i in marks if i in issues)])

    def test_row_order(self):
        s=load()["base"]
        for m,p,t in product(*(permutations(s[key]) for key in ("mappings","policy","service"))):
            self.assertEqual(inspect(dict(mappings=m,policy=p,service=t),[8,"staff","inner","stream",4100]),
                             ["candidate",["cards","stream",700]])


if __name__=="__main__":
    unittest.main()
