"""Synthetic sampled-rate white noise and bias walk, not a calibration tool."""
from random import Random
from math import sqrt, isfinite
from statistics import fmean
import argparse
import unittest

DT=.1
WHITE=.03
WALK=.004
COUNT=65536
SIZES=(1,4,16,64,256)


def scales(dt, white=WHITE, walk=WALK):
    if not all(isfinite(x) for x in (dt,white,walk)) or dt<=0 or min(white,walk)<0:
        raise ValueError("nonpositive step or invalid density")
    return white/sqrt(dt),walk*sqrt(dt)


def series(n=COUNT, dt=DT, seed=42042):
    wn,bn=Random(seed),Random(seed+1)
    sw,sb=scales(dt)
    white,bias=[],[]
    b=0.
    for _ in range(n):
        white.append(wn.gauss(0,sw))
        b+=bn.gauss(0,sb)
        bias.append(b)
    return white,bias,[x+y for x,y in zip(white,bias)]


def adjacent_pair_av(seq, m):
    if type(m) is not int or m<1 or len(seq)<2*m:
        raise ValueError("no full adjacent block pairs")
    diffs=[fmean(seq[j+m:j+2*m])-fmean(seq[j:j+m])
           for j in range(0,len(seq)-2*m+1,2*m)]
    return len(diffs),sqrt(fmean(d*d for d in diffs)/2)


def theory(dt, m, white=WHITE, walk=WALK):
    scales(dt,white,walk)
    if type(m) is not int or m<1:
        raise ValueError("positive integer block length required")
    t=dt*m
    a=white/sqrt(t)
    b=walk*sqrt(t/3+dt*dt/(6*t))
    return a,b,sqrt(a*a+b*b)


class Check(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.signals=series()

    def test_density_and_dt_unit_contract(self):
        a,b=scales(.1)
        c,d=scales(.4)
        self.assertAlmostEqual(c,a/2)
        self.assertAlmostEqual(d,2*b)
        for x in (0.,-.1,float("nan")):
            with self.assertRaises(ValueError):
                scales(x)

    def test_constant_removed_linear_slope_visible(self):
        n,m,k=160,8,.07
        offset=[2.]*n
        ramp=[k*i*DT+2 for i in range(n)]
        self.assertEqual(adjacent_pair_av(offset,m),(10,0))
        self.assertAlmostEqual(adjacent_pair_av(ramp,m)[1],k*m*DT/sqrt(2))

    def test_model_formula_small_m_from_independent_coefficients(self):
        for m in (1,2,7,32):
            amp=[sum((1 if i>m else -1)/m for i in range(j,2*m+1))
                 for j in range(1,2*m+1)]
            self.assertAlmostEqual(theory(DT,m)[1]**2,sum(a*a for a in amp)*WALK**2*DT/2)
        with self.assertRaises(ValueError):
            adjacent_pair_av([0,1],2)

    def test_white_falls_walk_rises_for_fixed_fixture(self):
        a,b=([adjacent_pair_av(v,m)[1] for m in SIZES] for v in self.signals[:2])
        self.assertTrue(all(x>y for x,y in zip(a,a[1:])))
        self.assertTrue(all(x<y for x,y in zip(b,b[1:])))
        self.assertLess(a[-1],b[-1])
        self.assertGreater(a[0],b[0])

    def test_empirical_tracks_finite_interval_formula(self):
        for m in SIZES:
            n=COUNT//(2*m)
            for values,wanted in zip(self.signals,theory(DT,m)):
                got_n,got=adjacent_pair_av(values,m)
                self.assertEqual(got_n,n)
                self.assertLess(abs(got/wanted-1),.22)

    def test_same_physical_window_distinguishes_dt(self):
        x=theory(.1,100)
        y=theory(.5,20)
        self.assertAlmostEqual(x[0],y[0])
        self.assertLess(abs(x[1]/y[1]-1),.001)
        self.assertNotEqual(scales(.1),scales(.5))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--test",action="store_true")
    a=p.parse_args()
    if a.test:
        unittest.main(argv=["noise_windows.py"],verbosity=2)
    else:
        signals=series()
        print("tau_seconds complete_pair_count white_empirical walk_empirical mixed_empirical theory_white/walk/mixed")
        for m in SIZES:
            measure=[adjacent_pair_av(v,m) for v in signals]
            print(m*DT,measure[0][0],*(f"{v:.7f}" for _,v in measure),
                  tuple(round(v,7) for v in theory(DT,m)))
