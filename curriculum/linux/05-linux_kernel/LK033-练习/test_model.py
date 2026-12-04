import itertools
import unittest
from model import schedule


class FairTests(unittest.TestCase):
    def test_modes(self):
        group=[("A","B")]*12
        self.assertEqual(schedule({"A":1,"B":1},group),(list("ABABABABABAB"),{"A":6,"B":6},{"A":"6","B":"6"}))
        self.assertEqual(schedule({"A":2,"B":1},group),(list("ABAABAABAABA"),{"A":8,"B":4},{"A":"4","B":"4"}))

    def test_cross_product_oracle(self):
        groups = ((),("A",),("B",),("B","A"))
        for a,b,eligible in itertools.product(range(1,4),range(1,4),itertools.product(groups,repeat=6)):
            ref=[]
            for group in eligible:
                if not group:
                    expected=None
                elif len(group)==1:
                    expected=group[0]
                else:
                    expected="A" if ref.count("A")*b <= ref.count("B")*a else "B"
                ref.append(expected)
            found,total,_=schedule({"A":a,"B":b},eligible)
            self.assertEqual((found,total),(ref,{k:ref.count(k) for k in ("A","B")}))

    def test_scope_counterexamples(self):
        w = {"A":2,"B":1}
        self.assertEqual(schedule(w,[("B",)]*6)[1], {"A":0,"B":6})
        self.assertEqual(schedule(w,[(),("A",),("B",)])[0], [None,"A","B"])
        self.assertEqual(schedule(w,[("A","B")])[0], ["A"])
        self.assertEqual(schedule(w,[("B","A")])[0], ["A"])
        # Idle ticks past the end do not create service.
        self.assertEqual(schedule(w,[("A","B")]*12+[()]*5)[1], {"A":8,"B":4})
