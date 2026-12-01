"""Analytic transitions for two synthetic Hurwitz shear modes."""
import math
import unittest


def vec(a,x):
    return tuple(sum(t*z for t,z in zip(row,x)) for row in a)


def trans(mode,h,g=3.):
    e=math.exp(-h)
    if mode=="A":
        return ((e,g*h*e),(0.,e))
    if mode=="B":
        return ((e,0.),(g*h*e,e))
    raise ValueError(mode)


def trace(schedule,x=(1.,0.),g=3.):
    t=0.
    yield t,x
    for mode,h in schedule:
        x=vec(trans(mode,h,g),x)
        t+=h
        yield t,x


def value(mode,x):
    a,b=x
    if mode=="A":
        return .5*a*a+1.5*a*b+2.75*b*b
    if mode=="B":
        return 2.75*a*a+1.5*a*b+.5*b*b
    raise ValueError(mode)


def factor(h,g=3.):
    c=g*h
    return math.exp(-2*h)*(2+c*c+c*math.sqrt(c*c+4))/2


class Checks(unittest.TestCase):
    def test_each_mode_initial_transient_still_decays(self):
        for mode,x in (("A",(0.,1.)),("B",(1.,0.))):
            self.assertGreater(math.hypot(*vec(trans(mode,.5),x)),1.)
            self.assertLess(math.hypot(*vec(trans(mode,20.),x)),1e-6)

    def test_alternation_exact_growing_eigenvector(self):
        x0=(1.,2.)
        lam=factor(.5)
        self.assertAlmostEqual(lam,4/math.e)
        seq=(("A",.5),("B",.5))*20
        actual=list(trace(seq,x0))[-1][1]
        expect=tuple(lam**20*v for v in x0)
        self.assertLess(math.dist(actual,expect)/math.hypot(*expect),1e-12)
        self.assertGreater(math.hypot(*actual)/math.hypot(*x0),2000)

    def test_slower_alternation_contracts_for_same_pair(self):
        self.assertLess(factor(3.),.21)
        seq=(("A",3.),("B",3.))*10
        self.assertLess(math.hypot(*list(trace(seq))[-1][1]),1e-6)

    def test_separate_lyapunov_decrease_but_switch_jump(self):
        x=(0.,1.)
        self.assertAlmostEqual(value("A",x)/value("B",x),5.5)
        for mode in ("A","B"):
            for start in ((0.,1.),(.3,-.2),(1.,1.)):
                step=vec(trans(mode,1e-5),start)
                rate=(value(mode,step)-value(mode,start))/1e-5
                self.assertAlmostEqual(rate,-sum(s*s for s in start),places=4)
                self.assertLess(value(mode,vec(trans(mode,.5),start)),value(mode,start))

    def test_global_dwell_bound_without_fixed_alternation(self):
        # Exact comparison e^-h*(1+3h) <= exp(-.3h) for h >= 4.
        seq=[("AB"[i%2],4+(i%5)*.2) for i in range(12)]
        x0=(.3,-1.)
        for t,x in trace(seq,x0):
            self.assertLessEqual(math.hypot(*x),math.hypot(*x0)*math.exp(-.3*t)+1e-15)

    def test_tighter_transition_bound_for_dwell_three(self):
        seq=[("AB"[i%2],3+(i%5)*.13) for i in range(14)]
        x0=(.3,-1.)
        for t,x in trace(seq,x0):
            self.assertLessEqual(math.hypot(*x),math.hypot(*x0)*math.exp(-.2*t)+1e-15)
        for h in (3.,3.13,8.,21.):
            self.assertLessEqual(math.asinh(1.5*h),.8*h)

    def test_common_certificate_with_short_irregular_dwell(self):
        seq=[("AB"[i%2],.003+(i%7)*.013) for i in range(180)]
        x0=(1.,.5)
        for t,x in trace(seq,x0,g=1.2):
            self.assertLessEqual(math.hypot(*x),math.hypot(*x0)*math.exp(-.4*t)+1e-13)


def demo():
    for h in (.5,3.):
        t,x=list(trace((("A",h),("B",h))*10,(1.,2.)))[-1]
        print(f"h={h:.1f} T={t:g} pair_factor={factor(h):.9f} final_norm={math.hypot(*x):.9g}")
    x=(0.,1.)
    print(f"mode switch at x={x}: V_B={value('B',x):.6f} V_A={value('A',x):.6f}")
    print("common demo: shear=1.2; norm decay certificate exp(-0.4 t)")


if __name__=="__main__":
    import sys
    if sys.argv[1:]==["--demo"]:
        demo()
    else:
        unittest.main()
