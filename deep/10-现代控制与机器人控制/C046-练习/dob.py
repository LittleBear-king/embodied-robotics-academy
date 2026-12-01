"""Offline synthetic DOB on a causal delayed discrete plant."""
from collections import namedtuple
import math
import sys
import unittest

Row = namedtuple("Row", "k y measured u residual estimate")


def replay(lam, signal, noise, *, gain=1, a=.75, base=0, init=0):
    x=prev_y=u=0.0
    estimate=init
    for k,(d,n) in enumerate(zip(signal,noise,strict=True),1):
        x=a*x+(1-a)*gain*(u+d)
        y=x+n
        residual=(y-a*prev_y)/(1-a)-u
        estimate=lam*estimate+(1-lam)*residual
        u=base-estimate
        yield Row(k,x,y,u,residual,estimate)
        prev_y=y


def rms(v):
    return math.sqrt(math.fsum(x*x for x in v)/len(v))


def step(lam, n=120):
    return list(replay(lam,[0]*20+[1]*(n-20),[0]*n))


def noise_only(lam,n=160):
    return list(replay(lam,[0]*n,[.01*(-1)**k for k in range(n)]))


class Evidence(unittest.TestCase):
    def test_declared_step_and_compensation_timing(self):
        for lam in (.2,.8,.95):
            rows=step(lam)
            self.assertEqual(rows[19].estimate,0)
            self.assertAlmostEqual(rows[20].y,.25)
            for j in range(1,25):
                self.assertAlmostEqual(rows[19+j].estimate,1-lam**j)
            self.assertLess(abs(rows[-1].y),.01)

    def test_alternating_noise_steady_gain_oracle(self):
        for lam in (.2,.8,.95):
            got=rms([r.estimate for r in noise_only(lam)[-20:]])
            expected=.01*7*(1-lam)/(1+lam)
            self.assertAlmostEqual(got,expected,places=5)

    def test_bandwidth_tradeoff(self):
        limits=[next(r.k for r in step(lam) if r.estimate>=.9)
                for lam in (.2,.8,.95)]
        noise=[rms([r.u for r in noise_only(lam)[-20:]])
               for lam in (.2,.8,.95)]
        self.assertEqual(limits,[22,31,65])
        self.assertGreater(noise[0],noise[1])
        self.assertGreater(noise[1],noise[2])

    def test_gain_mismatch_pole_and_hidden_instability(self):
        for lam,pole in ((.2,-1.4),(.8,.4)):
            rows=list(replay(lam,[0]*15,[0]*15,gain=3,init=.01))
            for j,r in enumerate(rows):
                self.assertAlmostEqual(r.estimate,lam*.01*pole**j)
            self.assertEqual(abs(rows[-1].estimate)>abs(rows[0].estimate),
                             abs(pole)>1)

    def test_residual_is_not_identified_external_force(self):
        rows=list(replay(.8,[0]*30,[0]*30,gain=1.5,base=.9))
        self.assertAlmostEqual(rows[1].residual,.45)
        self.assertGreater(rows[-1].estimate,0)
        with self.assertRaises(ValueError):
            list(replay(.8,[0,0],[0]))


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        for lam in (.2,.8,.95):
            delay=next(r.k-20 for r in step(lam) if r.estimate>=.9)
            nrms=rms([r.u for r in noise_only(lam)[-20:]])
            print(f"lambda={lam:.2f} samples90={delay} noise_u_RMS={nrms:.8f}")
    else:
        unittest.main()
