import unittest
from copy import deepcopy
from itertools import combinations,product

from model import inspect, load, rollback

D=load()
P,K=D["policy"],D["known"]

class Tests(unittest.TestCase):
    def test_fixed(self):
        want=[(),("missing:library",),("forbidden:builder",),("wrong:settings",),("wrong:platform",)]
        for (name, patch), expected in zip(D["scenarios"],want):
            candidate=dict(deepcopy(K),**patch)
            self.assertEqual(inspect(P,candidate),expected,name)
            self.assertEqual(rollback(P,candidate,K),
                             ("paper_recovery_verified" if expected else "candidate_pass",expected))
        bad=dict(K,entry="other")
        self.assertEqual(rollback(P,bad,bad),("recovery_unproven",("wrong:entry",)))
        for layers in ("layer",[["service","service"]],[[False]],[[""]]):
            with self.assertRaises(ValueError):
                inspect(P,dict(K,layers=layers))

    def test_matrix(self):
        names=sorted(P["required"]+P["forbidden"]+["other"])
        for n in range(len(names)+1):
            for selected in combinations(names,n):
                for plat,entry,user in product((False,True),repeat=3):
                    image=dict(K,platform=P["platform"] if plat else "bad",
                               entry=P["entry"] if entry else "bad",layers=[list(selected)],
                               settings=P["settings"] if user else {})
                    expected=plat and entry and user and all(x in selected for x in P["required"]) and n==5
                    self.assertEqual(not inspect(P,image),expected)
                    self.assertEqual(inspect(P,image),inspect(P,dict(image,layers=[list(selected[::-1])])))

if __name__=="__main__":
    unittest.main()
