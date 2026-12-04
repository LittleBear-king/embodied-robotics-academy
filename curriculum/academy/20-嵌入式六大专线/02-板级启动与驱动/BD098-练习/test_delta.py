from itertools import product
import unittest
from delta_model import Evidence, compare

SCOPE = "paper-A"
EDGES = (("a","b"),("a","c"),("b","c"))

class Review(unittest.TestCase):
    def test_named_diff(self):
        result = compare(SCOPE,(("b","a"),),(
            Evidence(SCOPE,("a","b"),"absent"),Evidence(SCOPE,("c","a"),"present")))
        self.assertEqual(result,(
            (("a","b"),True,"absent","appears_removed"),
            (("a","c"),False,"present","appears_added"),
            (("b","c"),False,"unresolved","needs_evidence")))
        self.assertEqual(compare(SCOPE,(),())[0][-1],"needs_evidence")

    def test_independent_worlds(self):
        worlds = tuple(product((0,1),repeat=3))
        counts = dict.fromkeys(("appears_added","appears_removed","agrees","needs_evidence"),0)
        checked = 0
        for before,current in product(worlds, product((0,1,None),repeat=3)):
            view = tuple(Evidence(SCOPE,key,{0:"absent",1:"present"}[x])
                         for key,x in zip(EDGES,current) if x is not None)
            possible = [w for w in worlds if all(x is None or x==y for x,y in zip(current,w))]
            expected = []
            for i in range(3):
                diffs = {w[i]-before[i] for w in possible}
                expected.append({-1:"appears_removed",0:"agrees",1:"appears_added"}[
                    next(iter(diffs))] if len(diffs)==1 else "needs_evidence")
            found = compare(SCOPE,tuple(x for x,p in zip(EDGES,before) if p),view)
            self.assertEqual(tuple(r[-1] for r in found),tuple(expected))
            for label in expected:
                counts[label] += 1
            checked += 1
        self.assertEqual(checked,216)
        self.assertEqual(counts,{"appears_added":108,"appears_removed":108,
                                 "agrees":216,"needs_evidence":216})

    def test_permutation_and_direction(self):
        first = (Evidence(SCOPE,("a","c"),"present"),Evidence(SCOPE,("b","c"),"absent"))
        second = tuple(Evidence(r.target,r.edge[::-1],r.mark) for r in reversed(first))
        self.assertEqual(compare(SCOPE,(("a","b"),),first),compare(SCOPE,(("b","a"),),second))

    def test_invalid(self):
        item = Evidence(SCOPE,("a","b"),"present")
        for base, evidence in (([],()),((("a","b"),("b","a")),()),
                               ((),(item,Evidence(SCOPE,("b","a"),"unresolved"))),
                               ((),(Evidence("paper-B",("a","b"),"present"),)),
                               ((),(Evidence(SCOPE,("a","a"),"absent"),)),
                               ((),(Evidence(SCOPE,("a","b"),"needed"),))):
            with self.assertRaises(ValueError):
                compare(SCOPE,base,evidence)

if __name__ == "__main__":
    unittest.main()
