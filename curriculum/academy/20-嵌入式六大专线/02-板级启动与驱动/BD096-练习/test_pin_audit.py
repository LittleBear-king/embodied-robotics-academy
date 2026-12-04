from itertools import product, combinations
import unittest
from pin_audit_model import audit

ROLES = ("observe","label","copy")
ENDPOINTS = ("a","b","c")

def pool(*bits):
    return frozenset(bits)

def rows(sets):
    return tuple(zip(ROLES,sets))

class Review(unittest.TestCase):
    def test_named_examples(self):
        greedy_trap = rows((pool("a","b"),pool("a"),pool("b","c")))
        self.assertEqual(audit(greedy_trap),("feasible",(
            ("observe","b"),("label","a"),("copy","c"))))
        three_for_two = rows((pool("a","b"),)*3)
        self.assertEqual(audit(three_for_two),("infeasible",ROLES,("a","b"),1))
        empty = rows((pool(),pool("a"),pool("b","c")))
        self.assertEqual(audit(empty),("infeasible",("observe",),(),1))

    def test_independent_bruteforce(self):
        options = [x for n in range(4) for x in map(frozenset,combinations(ENDPOINTS,n))]
        counts = [0,0,0,0]
        for allowed in product(options,repeat=3):
            valid = {seq for seq in product(*allowed) if len(set(seq)) == 3}
            chosen = audit(rows(allowed))
            self.assertEqual(chosen[0]=="feasible",bool(valid))
            if valid:
                self.assertEqual(tuple(r for r,p in chosen[1]),ROLES)
                self.assertIn(tuple(p for r,p in chosen[1]),valid)
                counts[0] += 1
            else:
                _,group,reported,gap = chosen
                reachable = {p for r in group for p in allowed[ROLES.index(r)]}
                self.assertEqual(set(reported),reachable)
                self.assertEqual(gap,len(group)-len(reachable))
                self.assertGreater(gap,0)
                counts[len(group)] += 1
            self.assertEqual(audit(rows(allowed)[::-1]),chosen)
        self.assertEqual(counts,[247,169,57,39])

    def test_pair_shortage_not_total_shortage(self):
        a = rows((pool("a"),pool("a"),pool("b","c")))
        self.assertEqual(set().union(*(p for _,p in a)),set(ENDPOINTS))
        self.assertEqual(audit(a),("infeasible",("observe","label"),("a",),1))

    def test_invalid_and_unbound(self):
        r = rows((pool("a"),pool("b"),pool("c")))
        for bad in (list(r),r[:-1],r+r[:1],r[:2]+(("copy",{"c"}),),
                    r[:2]+(("copy",pool("other")),)):
            with self.assertRaises(ValueError):
                audit(bad)
if __name__ == "__main__":
    unittest.main()
