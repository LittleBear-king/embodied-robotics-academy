from fractions import Fraction as F
import unittest


def probabilities(*values):
    result=tuple(map(F, values))
    if any(not 0<=x<=1 for x in result):
        raise ValueError("outside probability range")
    return result


def overlap_bounds(p, q):
    p,q=probabilities(p,q)
    return max(F(0),p+q-1),min(p,q)


def joint(p, q, both):
    p,q,both=probabilities(p,q,both)
    lo,hi=overlap_bounds(p,q)
    if not lo<=both<=hi:
        raise ValueError("incompatible joint mass")
    return 1-p-q+both,p-both,q-both,both


def common_model(common, local_a, local_b, *, residual="unknown"):
    """Common event fails both; local failures are conditional on its absence."""
    c,a,b=probabilities(common,local_a,local_b)
    if residual=="unknown":
        lo,hi=overlap_bounds(a,b)
        return c+(1-c)*lo,c+(1-c)*hi
    if residual=="independent":
        return c+(1-c)*a*b
    raise ValueError("invalid residual model")


class Tests(unittest.TestCase):
    def test_same_marginals(self):
        for x,expected in (("0","1"),("1/100","99/100"),("1/10","9/10")):
            table=joint("1/10","1/10",x)
            self.assertEqual(1-table[-1],F(expected))
            self.assertEqual((table[1]+table[-1],table[2]+table[-1]),(F(1,10),)*2)
        self.assertEqual(overlap_bounds("1/10","1/10"),(0,F(1,10)))

    def test_common(self):
        self.assertEqual(common_model("1/20","1/19","1/19",residual="independent"),F(1,19))
        self.assertEqual(common_model("1/20","1/19","1/19"),(F(1,20),F(1,10)))
        self.assertEqual(common_model(0,"1/10","1/10",residual="independent"),F(1,100))
        self.assertEqual(common_model(1,0,0),(1,1))

    def test_invalid(self):
        for data in (("1/10","1/10","1/5"),("9/10","9/10","1/10"),("-1","0","0")):
            with self.assertRaises(ValueError):
                joint(*data)
        with self.assertRaises(ValueError):
            common_model("1/20","1/19","1/19",residual="guessed")


if __name__=="__main__":
    unittest.main(verbosity=2)
