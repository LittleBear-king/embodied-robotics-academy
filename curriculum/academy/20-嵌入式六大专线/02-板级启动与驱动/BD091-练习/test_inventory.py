from itertools import product
import unittest
from inventory_model import Part, rebuild

ORDER = ("core","support","left","right")
SCOPE = "paper-A"
def rows(states):
    return tuple(Part(SCOPE,location,condition) for location,condition in zip(ORDER,states))

class Review(unittest.TestCase):
    def test_named_cases(self):
        a = rebuild(SCOPE,rows(("present","present","unknown","present")))
        self.assertEqual(a, (
            (("left","unresolved",(),("left",)),("right","supported",(),())),
            (("read","supported",("right",),(),("left",)),
             ("show","unresolved",(),(),("left",)))))
        b = rebuild(SCOPE,rows(("present","unfitted","unknown","unknown")))
        self.assertEqual(tuple(r[1] for r in b[1]),("excluded","excluded"))
        self.assertEqual(b[0][0],("left","excluded",("support",),("left",)))
        c = rebuild(SCOPE,rows(("present","present","unfitted","present")))
        self.assertEqual(tuple(r[1] for r in c[1]),("supported","excluded"))

    def test_independent_worlds(self):
        worlds = tuple(product((False,True),repeat=4))
        expect = {frozenset((True,)):"supported", frozenset((False,)):"excluded",
                  frozenset((False,True)):"unresolved"}
        totals = [[0,0,0] for _ in range(4)]
        for spec in product(("present","unfitted","unknown"),repeat=4):
            possible = [w for w in worlds if all(s == "unknown" or (s == "present") == v
                        for s,v in zip(spec,w))]
            result = [[],[],[],[]]
            for c,s,l,r in possible:
                result[0].append(c and s and l)
                result[1].append(c and s and r)
                result[2].append(c and s and (l or r))
                result[3].append(c and s and l)
            verdicts = tuple(expect[frozenset(group)] for group in result)
            observed = rebuild(SCOPE,rows(spec))
            self.assertEqual(tuple(row[1] for group in observed for row in group),verdicts)
            self.assertEqual(rebuild(SCOPE,tuple(reversed(rows(spec)))),observed)
            for i,status in enumerate(verdicts):
                totals[i][("supported","excluded","unresolved").index(status)] += 1
        self.assertEqual(totals, [[3,57,21],[3,57,21],[5,49,27],[3,57,21]])

    def test_refinement_invariance(self):
        checked = 0
        for spec in product(("present","unfitted","unknown"),repeat=4):
            before = rebuild(SCOPE,rows(spec))[1]
            for i, val in enumerate(spec):
                if val == "unknown":
                    for found in ("present","unfitted"):
                        after = rebuild(SCOPE,rows(spec[:i]+(found,)+spec[i+1:]))[1]
                        for earlier,later in zip(before,after):
                            if earlier[1] != "unresolved":
                                self.assertEqual(earlier[1],later[1])
                        checked += 1
        self.assertEqual(checked,216)

    def test_scope_rejections_and_missing(self):
        complete = rows(("present",)*4)
        self.assertEqual(rebuild(SCOPE,complete[:-1]),
                         rebuild(SCOPE,complete[:-1]+(Part(SCOPE,"right","unknown"),)))
        for bad in (list(complete), complete+complete[:1], (Part("paper-B","core","present"),),
                    (Part(SCOPE,"supplier-sku","present"),), (Part(SCOPE,"core","yes"),)):
            with self.assertRaises(ValueError):
                rebuild(SCOPE,bad)

if __name__ == "__main__":
    unittest.main()
