"""Synthetic scalar shared-odometry fusion. No hardware or input logs."""
from fractions import Fraction as F
from math import sqrt
from random import Random
import argparse
import unittest

PRIOR_VAR=F(4)
VAR=F(1)


def pair_equivalent(z, variance, c):
    v,c=F(variance),F(c)
    if v<=0 or not -v<c<v:
        raise ValueError("pair covariance not positive definite; handle shared mode explicitly")
    return sum(map(F,z))/2,(v+c)/2


def claim(mean, p, z, r):
    p,r=F(p),F(r)
    if min(p,r)<=0:
        raise ValueError("positive variance required")
    k=p/(p+r)
    return (1-k)*F(mean)+k*F(z),(1-k)*p,k


def actual_error_var(p, v, covariance, k):
    p,v,c,k=map(F,(p,v,covariance,k))
    return (1-k)**2*p+k*k*(v+c)/2


def exact_dedup(rows):
    by_key={}
    for key,value in rows:
        if key in by_key and value!=by_key[key]:
            raise ValueError("conflicting events share canonical lineage")
        by_key[key]=value
    return list(by_key.items())


def true_ensemble(correlation,assumed_c,m=20000,seed=46046):
    rng=Random(seed)
    c=float(correlation)
    if not 0<=c<=1:
        raise ValueError("synthetic generator only uses nonnegative correlation")
    r=float((VAR+F(assumed_c))/2)
    k=float(PRIOR_VAR)/(float(PRIOR_VAR)+r)
    claimed=float(PRIOR_VAR)*(1-k)
    sum_sq=0.
    for _ in range(m):
        # Repeated experiments share the scenario seed, not observations within an estimator.
        prior=2*rng.gauss(0,1)
        a,b=rng.gauss(0,1),rng.gauss(0,1)
        z1,z2=a,c*a+sqrt(1-c*c)*b
        estimate=(1-k)*prior+k*(z1+z2)/2
        sum_sq+=estimate*estimate
    return claimed,sum_sq/m,sum_sq/(m*claimed)


def example(nominal_c,true_c):
    z,r=pair_equivalent((3,3),VAR,nominal_c)
    mean,post,k=claim(0,PRIOR_VAR,z,r)
    real=actual_error_var(PRIOR_VAR,VAR,true_c,k)
    return mean,post,k,real,real/post


class Checks(unittest.TestCase):
    def test_independent_normal_equation(self):
        mean,post,k,real,ratio=example(0,0)
        self.assertEqual((mean,post,k,real,ratio),(F(8,3),F(4,9),F(8,9),F(4,9),F(1)))
        # Scalar information form independently counts one prior and two independent sources.
        self.assertEqual(post,1/(1/PRIOR_VAR+2/VAR))

    def test_exact_duplicate_dedup(self):
        key=("wheel-A","epoch-C",91,"raw")
        rows=exact_dedup([(key,3),(key,3)])
        self.assertEqual(rows,[(key,3)])
        self.assertEqual(claim(0,PRIOR_VAR,rows[0][1],VAR),
                         (F(12,5),F(4,5),F(4,5)))
        self.assertEqual(example(0,1)[-1],F(17,9))
        with self.assertRaises(ValueError):
            pair_equivalent((3,3),VAR,1)

    def test_partial_correlation_against_inverse(self):
        cov=F(3,4)
        z,r=pair_equivalent((2,4),1,cov)
        info=(2-2*cov)/(1-cov*cov)
        rhs=(2+4)*(1-cov)/(1-cov*cov)
        self.assertEqual(r,1/info)
        self.assertEqual(z,rhs/info)
        self.assertEqual(example(cov,cov)[1],F(28,39))
        self.assertEqual(example(0,cov)[-1],F(5,3))

    def test_relabeling_no_new_information_or_overdedup(self):
        a=("wheel-A","epoch-C",91,"raw")
        b=("wheel-A","epoch-C",92,"raw")
        self.assertEqual(len(exact_dedup([(a,2),(b,2)])),2)
        with self.assertRaisesRegex(ValueError,"conflicting"):
            exact_dedup([(a,2),(a,3)])

    def test_fixed_seed_monte_carlo(self):
        for truth,assumed,ratio in ((0,0,1),(.75,0,5/3),(1,0,17/9),(.75,.75,1),(1,1,1)):
            p,real,r=true_ensemble(truth,assumed)
            self.assertLess(abs(r-ratio),.05)
            self.assertAlmostEqual(r,real/p)

    def test_positive_contract(self):
        with self.assertRaises(ValueError):
            pair_equivalent((3,3),1,1.2)
        with self.assertRaises(ValueError):
            claim(0,0,0,1)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["odometry_reuse.py"],verbosity=2)
    else:
        for name,truth,assumed in (("independent",0,0),("partial-as-independent",.75,0),
                                   ("partial-corrected",.75,.75),("duplicate-double-counted",1,0),
                                   ("duplicate-deduplicated",1,1)):
            print(name,"claimed/empirical/ratio",true_ensemble(truth,assumed))
        print("one reading, known exact clone removed:",claim(0,PRIOR_VAR,3,VAR))
