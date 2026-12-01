"""Offline synthetic mixture: empirical tails need more than mean and variance."""
from fractions import Fraction as Q
from math import erfc, sqrt
import unittest


X=(6,7,8,6,7,8)
Y=(12,13,14,12,13,14)
A=(7,)*4+(13,)*4
B=(4,)+(10,)*6+(16,)
LOW,HIGH=Q(6),Q(14)


def qseq(x):
    x=tuple(map(Q,x))
    if not x:
        raise ValueError("nonempty sample required")
    return x


def mean(x):
    x=qseq(x)
    return sum(x)/len(x)


def popvar(x):
    x=qseq(x)
    mu=mean(x)
    return mean((a-mu)**2 for a in x)


def median(x):
    x=sorted(qseq(x))
    n=len(x)
    return (x[(n-1)//2]+x[n//2])/2


def robust(x):
    x=sorted(qseq(x))
    m=median(x)
    half=len(x)//2
    if not half:
        raise ValueError("two nonempty halves required")
    return m,median(abs(v-m) for v in x),median(x[-half:])-median(x[:half])


def tails(x,lo=LOW,hi=HIGH):
    x=qseq(x)
    if lo>hi:
        raise ValueError("invalid interval")
    return sum(v<lo for v in x),sum(v>hi for v in x),len(x)


def strata(groups):
    grid=[qseq(g) for g in groups]
    if not grid:
        raise ValueError("known groups required")
    flat=tuple(v for g in grid for v in g)
    mu=mean(flat)
    inside=sum(len(g)*popvar(g) for g in grid)/len(flat)
    between=sum(len(g)*(mean(g)-mu)**2 for g in grid)/len(flat)
    return inside,between,popvar(flat)


class Lab(unittest.TestCase):
    def test_cluster_summary_is_not_law_for_each_stream(self):
        self.assertEqual((mean(X),mean(Y),mean(X+Y)),(7,13,10))
        self.assertNotIn(10,X+Y)
        self.assertEqual((robust(X),robust(Y),robust(X+Y)),
                         ((7,1,2),(13,1,2),(10,3,6)))
        self.assertEqual(strata((X,Y)),(Q(2,3),9,Q(29,3)))
        self.assertEqual(sum(strata((X,Y))[:2]),strata((X,Y))[2])

    def test_same_moments_different_empirical_tails(self):
        for p in (A,B):
            self.assertEqual((mean(p),popvar(p)),(10,9))
        self.assertEqual(tails(A),(0,0,8))
        self.assertEqual(tails(B),(1,1,8))
        p_model=erfc(4/(3*sqrt(2)))
        self.assertTrue(0.18<p_model<0.19)
        self.assertNotIn(p_model,(0,0.25))

    def test_inclusive_bounds_are_teaching_rule_only(self):
        self.assertEqual(tails(X+Y),(0,0,12))
        self.assertEqual(tails(X+Y,Q(7),Q(13)),(2,2,12))
        with self.assertRaises(ValueError):
            tails(X+Y,14,6)

    def test_outlier_changes_mean_more_but_robust_is_not_invariant(self):
        a=(8,9,10,11,12)
        self.assertEqual((mean(a),robust(a)[:2]),(10,(10,1)))
        self.assertEqual((mean(a+(100,)),robust(a+(100,))[:2]),
                         (25,(Q(21,2),Q(3,2))))

    def test_order_does_not_prove_stability(self):
        chronological=X+Y
        interleaved=tuple(v for pair in zip(X,Y) for v in pair)
        self.assertEqual(sorted(chronological),sorted(interleaved))
        self.assertEqual((mean(chronological[:6]),mean(chronological[6:])),(7,13))
        self.assertEqual((mean(interleaved[:6]),mean(interleaved[6:])),(10,10))

    def test_unequal_strata_counts_must_weight(self):
        r=strata((X,Y+Y))
        self.assertEqual(r,(Q(2,3),8,Q(26,3)))
        self.assertEqual(r[0]+r[1],r[2])
        self.assertEqual(mean(X+Y+Y),11)
        with self.assertRaises(ValueError):
            robust(())


if __name__=="__main__":
    print("synthetic pooled mean/robust",mean(X+Y),robust(X+Y),
          "within/between/total",strata((X,Y)),
          "matching moments but distinct empirical tails",tails(A),tails(B),flush=True)
    unittest.main(verbosity=2)
