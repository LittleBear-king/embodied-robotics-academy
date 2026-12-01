"""Exact one-dimensional finite examples of strict and soft priorities."""
from math import isfinite
import sys
import unittest


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def strict_line(primary_row,primary_target,secondary_target):
    """Minimum Euclidean distance to a secondary vector under one equality."""
    row=tuple(primary_row)
    den=dot(row,row)
    if not den>0:
        raise ValueError("nonzero primary row required")
    distance=(primary_target-dot(row,secondary_target))/den
    return tuple(x+distance*j for x,j in zip(secondary_target,row))


def clipped(z,lower,upper):
    if lower>upper:
        raise ValueError("empty interval")
    return min(upper,max(lower,z))


def both_scalar(primary,secondary,weight,lower=-4.,upper=4.):
    if not isfinite(weight) or weight<=0:
        raise ValueError("positive finite task weight")
    strict=clipped(primary,lower,upper)
    soft=clipped((weight*primary+secondary)/(weight+1),lower,upper)
    return strict,soft


def pair_bound(primary,secondary,weight,ylimit=2.):
    """Minimize w*(x-primary)^2+(x+y-secondary)^2, y in [0,ylimit]."""
    if ylimit<0 or not isfinite(weight) or weight<=0:
        raise ValueError("valid bound and positive finite task weight")
    y=clipped(secondary-primary,0.,ylimit)
    xs=(weight*primary+secondary-y)/(weight+1.)
    return (primary,y),(xs,y)


class Evidence(unittest.TestCase):
    def test_strict_line_achieves_primary_and_independent_secondary_optimality(self):
        out=strict_line((1.,1.),1.,(2.,2.))
        self.assertEqual(out,(.5,.5))
        self.assertEqual(sum(out),1.)
        def c(x):
            return sum((i-2.)**2 for i in x)
        for y in (-1.,0.,.3,.6,1.,3.):
            self.assertGreater(c((1-y,y)),c(out))
        self.assertAlmostEqual(dot((1.,-1.),tuple(x-2 for x in out)),0.)

    def test_large_finite_weight_does_not_equal_lexicographic(self):
        strict,soft=both_scalar(1.,-1.,9.)
        self.assertEqual(strict,1.)
        self.assertAlmostEqual(soft,.8)
        for w in (1.,9.,99.):
            s,p=both_scalar(1.,-1.,w)
            self.assertGreater(s,p)
            self.assertAlmostEqual(1-p,2/(w+1.))

    def test_infeasible_primary_preserve_achieved_output(self):
        strict,soft=both_scalar(1.,-1.,1.,-.5,.6)
        self.assertEqual((strict,soft),(.6,0.))
        self.assertAlmostEqual(abs(strict-1.),.4)
        self.assertGreater(abs(soft-1.),abs(strict-1.))

    def test_inequality_can_exhaust_useful_redundancy(self):
        hard,soft=pair_bound(1.,4.,1.)
        self.assertEqual(hard,(1.,2.))
        self.assertEqual(soft,(1.5,2.))
        self.assertAlmostEqual(sum(hard)-4.,-1.)
        self.assertAlmostEqual(sum(soft)-4.,-.5)
        self.assertEqual(hard[0]-1.,0.)
        self.assertGreater(soft[0]-1.,0.)
        self.assertEqual(pair_bound(1.,2.,1.),((1.,1.),(1.,1.)))

    def test_degenerate_rows_and_impossible_hard_interval_rejected(self):
        with self.assertRaises(ValueError):
            strict_line((0.,0.),1.,(2.,2.))
        with self.assertRaises(ValueError):
            both_scalar(1.,-1.,9.,2.,1.)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for strategy,vals in zip(("strict","soft"),pair_bound(1.,4.,1.)):
            print(strategy,vals,"primary residual",vals[0]-1.,
                  "secondary residual",sum(vals)-4.)
    else:
        unittest.main()
