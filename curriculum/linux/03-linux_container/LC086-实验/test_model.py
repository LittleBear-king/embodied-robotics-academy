from itertools import combinations,product
import unittest
from model import load,audit,reassess

D=load()
P,B=D["policy"],D["baseline"]

class Tests(unittest.TestCase):
    def test_fixed(self):
        situations = (
          ({}, "paper_pass"), ({"subject":"other"}, "foreign:subject"),
          ({"platform":"other"},"foreign:platform"), ({"scope":"build"},"foreign:scope"),
          ({"coverage":"unknown"},"unproven:coverage"),
          ({"components":[["app",""],["fmt","1"],["base","3"]]},"unproven:version"),
          ({"components":B["components"]+[["app","3"]]},"deny:identity"),
          ({"components":B["components"]+[["dev","1"]]},"deny:forbidden"),
          ({"edges":[["app","absent"]]},"deny:dangling_edge"),
          ({"edges":[["app","fmt"],["base","fmt"]]},"deny:required_closure"),
          ({"edges":B["edges"]+[["base","app"]]},"paper_pass")
        )
        for patch,want in situations:
            c=dict(B,**patch)
            self.assertEqual(audit(P,c),want)
            self.assertEqual(reassess(P,c,B),(want,"not_needed" if want=="paper_pass" else "paper_recovery"))
            if want!="paper_pass":
                self.assertEqual(reassess(P,c,c),(want,"recovery_unproven"))

    def test_graphs(self):
        nodes=["app","fmt","base"]
        links=list(product(nodes,repeat=2))
        for n in range(len(links)+1):
            for s in combinations(links,n):
                u=set(s)
                # With three nodes every destination has a simple path of length at most two.
                want = all(("app",dst) in u or any(("app",mid) in u and (mid,dst) in u for mid in nodes)
                           for dst in ("fmt","base"))
                for coverage in ("complete","unknown"):
                    d=dict(B,edges=list(s),coverage=coverage)
                    expected = "unproven:coverage" if coverage=="unknown" else "paper_pass" if want else "deny:required_closure"
                    self.assertEqual(audit(P,d),expected)
                    self.assertEqual(audit(P,dict(d,edges=list(reversed(s)),components=B["components"][::-1])),expected)

if __name__=="__main__":
    unittest.main()
