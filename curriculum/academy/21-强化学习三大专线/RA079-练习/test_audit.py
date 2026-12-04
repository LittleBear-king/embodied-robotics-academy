from fractions import Fraction as F
from itertools import combinations,permutations,product
from math import comb
import unittest
from audit import lineage,one_bit,report,row_and_group,separation,snapshot,use_events


class Verify(unittest.TestCase):
    def test_split_conditional_probability(self):
        row,group=row_and_group()
        # Condition on one fixed row lying outside train: four of seven siblings can enter.
        expected=F(4,7)+F(3,7)*F(1,2)
        self.assertEqual(row,(expected,comb(8,4)*16))
        self.assertEqual(group,(F(1,2),comb(4,2)*16))
        good=sum(all((2*g in picked)==(2*g+1 in picked) for g in range(4))
                 for picked in combinations(range(8),4))
        self.assertEqual(good,6)

    def test_one_bit_independent_complement(self):
        for k in range(1,13):
            self.assertEqual(one_bit(k),(1-F(1,2**k),F(1,2),2**(k+1)))

    def test_parent_components_independent_graph_oracle(self):
        g={"a":(),"b":("a",),"c":(),"d":("b","c"),"e":(),"f":("e",)}
        # Closure sets listed independently as a finite hand witness.
        witnesses={"a":{"a"},"b":{"a","b"},"c":{"c"},
                   "d":{"a","b","c","d"},"e":{"e"},"f":{"e","f"}}
        for x,y in product(g,repeat=2):
            status,ids=separation(g,[x],[y])
            self.assertEqual(set(ids),witnesses[x]&witnesses[y])
            self.assertEqual(status,"overlap" if ids else "declared-disjoint")

    def test_roles_and_freezes(self):
        a,b=snapshot({"q":1}),snapshot({"q":2})
        f,e,d=(1,"freeze","H",a),(2,"evaluate","H",a),(3,"diagnose","H",a)
        allowed=0
        for order in permutations((f,e,d)):
            # Reissue clock ticks according to delivered order: only genuine freeze/eval/diagnostic fits.
            rows=[(i,kind,pool,h) for i,(_,kind,pool,h) in enumerate(order)]
            allowed+=use_events(rows)[0]=="recorded"
        self.assertEqual(allowed,1)
        self.assertEqual(use_events([f,(2,"evaluate","H",b)])[0],"unbound-or-repeat")
        self.assertEqual(use_events([f,e,(3,"freeze","H",b)])[0],"already-exposed")
        self.assertEqual(use_events([(1,"evaluate","H",None)])[0],"invalid-snapshot")
        self.assertEqual(use_events([f,e,(3,"diagnose","H",b)])[0],"diagnostic-snapshot-mismatch")
        self.assertEqual(use_events([f,(2,"freeze","H",b)])[0],"prior-final-freeze")
        self.assertEqual(use_events([f,(1,"evaluate","H",a)])[0],"invalid-order")

    def test_snapshot_binding_and_unknowns(self):
        self.assertEqual(snapshot({"a":1,"b":2}),snapshot({"b":2,"a":1}))
        self.assertNotEqual(snapshot({"metric":"x","nodes":["d"]}),snapshot({"metric":"y","nodes":["d"]}))
        self.assertEqual(separation({},[],["x"]),("unknown-empty",()))
        for g in ({"x":None},{"x":("x",)},{"x":("y",),"y":("x",)},{"x":("y",)}):
            with self.assertRaises(ValueError):
                lineage(g,["x"])
            self.assertEqual(separation(g,["x"],["x"]),("unknown-lineage",()))

    def test_complete_demo(self):
        d=report()
        self.assertEqual(d["one_bit_four_queries_published_fresh_cases"],["15/16","1/2","32"])
        self.assertEqual(d["new_pool_after_diagnostic"],("recorded",("H1","H2")))
        self.assertEqual(d["spent_pool_after_diagnostic"],("already-exposed",("H1",)))
        self.assertEqual(d["disjoint_row_ids_shared_parent"],("overlap",("batch",)))


if __name__=="__main__":
    unittest.main()
