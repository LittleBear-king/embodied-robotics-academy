from collections import Counter
from fractions import Fraction
from itertools import product
import unittest
from model import fixture,random_p,score

def convolution(xs):
    freq=Counter({0:1})
    for x in xs:
        nxt=Counter()
        for k,n in freq.items():
            nxt[k-x]+=n
            nxt[k+x]+=n
        freq=nxt
    return Fraction(sum(n for k,n in freq.items() if abs(k)>=abs(sum(xs))),sum(freq.values()))

class TestObserver(unittest.TestCase):
    def setUp(self):
        self.f=fixture()

    def test_reference(self):
        a=score(self.f)
        self.assertEqual((a["n"],a["mean"],a["p"],a["median_interval"],a["confidence"],a["verdict"]),
                         (6,"7/2","1/32",[1,6],"31/32","cannot-establish-equivalence"))

    def test_independent_randomization(self):
        for xs in product(range(-2,3),repeat=4):
            self.assertEqual(random_p(xs),convolution(xs))
        self.assertEqual(random_p([-1,2,3,4,5,6]),Fraction(1,16))

    def test_scope_and_missing(self):
        f=self.f
        for patch in (dict(on=None),dict(off=None),dict(scope="other"),dict(order="unknown")):
            result=score(f|dict(rows=[f["rows"][0]|patch,*f["rows"][1:]]))
            self.assertEqual((result["n"],result["excluded"],result["verdict"]),(5,["A"],"insufficient"))
        result=score(f|dict(rows=[]))
        self.assertIsNone(result["p"])

    def test_exact_coverage_indicator(self):
        for n in range(1,8):
            patterns=list(product((0,1),repeat=n))
            covered=sum(0<sum(bits)<n for bits in patterns)
            f=self.f | dict(rows=[self.f["rows"][0]|dict(id=str(i)) for i in range(n)])
            self.assertEqual(Fraction(score(f)["confidence"]),Fraction(covered,len(patterns)))

    def test_practical_intervals(self):
        f=self.f
        minimal=[r|dict(on=r["off"]+1) for r in f["rows"]]
        too_high=[r|dict(on=r["off"]+3) for r in f["rows"]]
        self.assertEqual(score(f|dict(rows=minimal))["verdict"],"compatible-under-model")
        self.assertEqual(score(f|dict(rows=too_high))["verdict"],"harm-under-model")

    def test_duplicates_rejected(self):
        with self.assertRaises(ValueError):
            score(self.f|dict(rows=self.f["rows"]+[self.f["rows"][0]]))
        with self.assertRaises(ValueError):
            random_p([True])
