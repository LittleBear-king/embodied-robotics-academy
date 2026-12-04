from fractions import Fraction as F
from math import expm1, log
import unittest


def valid(n, alpha):
    a=F(alpha)
    if type(n) is not int or n<=0 or not 0<a<1:
        raise ValueError("need positive n and 0 < alpha < 1")
    return a


def upper(n, alpha="1/20"):
    a=valid(n,alpha)
    return -expm1((log(a.numerator)-log(a.denominator))/n)


def meets(n, target, alpha="1/20"):
    a=valid(n,alpha)
    p=F(target)
    if not 0<=p<=1:
        raise ValueError("invalid target")
    return (1-p)**n<=a


def fixed_cohort(records, *, independent_iid):
    rows=tuple(records)
    if not independent_iid or not rows or len({r[0] for r in rows})!=len(rows):
        raise ValueError("unverified independence or duplicate opportunity")
    if any(not k or outcome not in ("complete","failure","censored") for k,outcome in rows):
        raise ValueError("unknown evidence")
    if any(outcome=="failure" for _,outcome in rows):
        raise ValueError("not a zero-failure cohort")
    if any(outcome=="censored" for _,outcome in rows):
        raise ValueError("not a complete fixed cohort")
    return len(rows)


class Tests(unittest.TestCase):
    def test_exact_target(self):
        self.assertFalse(meets(298,"1/100"))
        self.assertTrue(meets(299,"1/100"))
        self.assertTrue(meets(1,"19/20"))
        self.assertFalse(meets(1,"949/1000"))

    def test_approximation(self):
        self.assertAlmostEqual(upper(10),0.2588655508930523)
        self.assertAlmostEqual(upper(100),0.02951304960703993)
        self.assertLess(upper(1),3)
        self.assertLess(upper(1000),upper(100))

    def test_evidence(self):
        self.assertEqual(fixed_cohort([("a","complete"),("b","complete")],
                                     independent_iid=True),2)
        for rows,iid in (([("a","complete")],False),([("a","complete")]*2,True),
                         ([("a","censored")],True),([("a","failure")],True),([],True)):
            with self.assertRaises(ValueError):
                fixed_cohort(rows,independent_iid=iid)
        for n,a in ((0,"1/20"),(1,"0"),(1,"1")):
            with self.assertRaises(ValueError):
                upper(n,a)


if __name__=="__main__":
    unittest.main(verbosity=2)
