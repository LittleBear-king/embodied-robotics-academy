from itertools import combinations, product
from fractions import Fraction
import unittest
from model import finite,no_detection,report,input_fixture

class Tests(unittest.TestCase):
    def test_completions(self):
        for row in product(("pass","fail","unseen"),repeat=6):
            values = {"pass":(1,),"fail":(0,),"unseen":(0,1)}
            ref = [Fraction(sum(s),6) for s in product(*(values[x] for x in row))]
            answer = finite(row)
            self.assertEqual(answer["bounds"],[str(min(ref)),str(max(ref))])
            self.assertEqual(answer["all"],"refuted" if max(ref)<1 else (
                "supported_on_inventory" if min(ref)==1 else "unknown"))

    def test_combinatorial_via_subsets(self):
        for n in range(1,9):
            for k,draw in product(range(n+1),repeat=2):
                subsets = list(combinations(range(n),draw))
                count = sum(all(item>=k for item in sub) for sub in subsets)
                self.assertEqual(no_detection(n,k,draw),Fraction(count,len(subsets)))
        self.assertEqual(no_detection(10,2,3),Fraction(7,15))

    def test_paper_identity_and_mutation(self):
        d = input_fixture()
        got = report(d)
        self.assertEqual(got["total"],{"pass":3,"fail":1,"unknown":4,"bounds":["3/8","7/8"],"all":"refuted"})
        self.assertEqual(got["groups"]["A"]["bounds"],["1/2","3/4"])
        self.assertEqual(got["groups"]["B"]["bounds"],["1/4","1"])
        self.assertEqual(got["conditions"]["light"]["bounds"],["1/4","3/4"])
        self.assertEqual(got["conditions"]["heavy"]["bounds"],["1/2","1"])
        self.assertIn(["b1","light","wrong_version"],got["cells"])
        self.assertIn(["b2","light","conflict"],got["cells"])
        self.assertEqual(got["outside"],1)
        d["observations"][4][3] = "fail"
        d["observations"].extend([d["observations"][0]]*20)
        self.assertEqual(report(d),got)
        d["observations"].append(["b1","v2","light","pass"])
        self.assertEqual(report(d)["total"]["bounds"],["1/2","7/8"])
        d["observations"][-1][3] = "fail"
        self.assertEqual(report(d)["total"]["bounds"],["3/8","3/4"])
        with self.assertRaises(ValueError):
            no_detection(7,8,1)
        with self.assertRaises(ValueError):
            finite([])
