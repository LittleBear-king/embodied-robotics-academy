import unittest
from itertools import permutations
from model import cases,replay

class Tests(unittest.TestCase):
    def test_receipts(self):
        rows=list(cases())
        self.assertEqual(len(rows),8)
        for n,a,b in rows:
            with self.subTest(case=n):
                self.assertEqual(a,b)

    def test_reverse_acceptance(self):
        names=("desk","note","side")
        for order in permutations(names):
            for teardown in permutations(names):
                events=[("validate","round-a",None,None)]
                events += [("stage","round-a",x,"ok") for x in order]
                events += [("cleanup","round-a",x,"released") for x in teardown]
                result=replay(order,events)
                self.assertEqual(result[0][-1][0]=="CLEAN",
                    order.index("desk")<order.index("note") and teardown==order[::-1])
                self.assertEqual(result[-1],["root"])

    def test_prefix_only(self):
        names=("desk","note","side")
        for done in range(len(names)):
            p=[("validate","round-a",None,None)]
            p += [("stage","round-a",x,"ok") for x in names[:done]]
            p += [("stage","round-a",names[done],"failed")]
            p += [("cleanup","round-a",x,"released") for x in reversed(names[:done])]
            if not done:
                p += [("cleanup","round-a",None,"released")]
            result=replay(names,p)
            self.assertEqual((result[1],result[2]),([],list(reversed(names[:done]))))
