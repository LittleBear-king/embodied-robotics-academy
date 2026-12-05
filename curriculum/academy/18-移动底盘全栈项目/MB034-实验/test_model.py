from decimal import Decimal as D,localcontext
from math import nextafter,inf
from itertools import product
from pathlib import Path
import json,unittest
from model import factors, step, naive, CUTOFF

def integral_oracle(a):
    # Integrate shifted exponential on [0,1] by grouping terms;
    # unlike optimized code, does not subtract binary cosine from 1.
    with localcontext() as ctx:
        ctx.prec=90
        a=D.from_float(a)
        real, imag, t, u=D(1),D(0),D(1),D(0)
        for k in range(1,66):
            t,u= -a*u/(k+1),a*t/(k+1)
            real+=t
            imag+=u
        return float(real),float(imag)

class Tests(unittest.TestCase):
    def test_grid(self):
        cases=json.loads(Path(__file__).with_name('cases.json').read_text())
        cases += [a/64 for a in range(-192,193)]
        cases += [s*2.**k for s,k in product((-1,1),range(-100,0))]
        for a in cases:
            x,y=factors(a)
            X,Y=integral_oracle(a)
            self.assertAlmostEqual(x,X,delta=5e-16)
            self.assertAlmostEqual(y,Y,delta=5e-16)
            if a and abs(a)<1e-4:
                self.assertAlmostEqual(y/a,Y/a,delta=2e-15)
            self.assertEqual(factors(-a),(x,-y))
    def test_join(self):
        for s in (-1,1):
            a,b,c=s*nextafter(CUTOFF,0),s*CUTOFF,s*nextafter(CUTOFF,inf)
            inner=factors(a)
            for p in (b,c):
                self.assertLessEqual(max(abs(x-y) for x,y in zip(inner,factors(p))),5e-16)
    def test_reference_displacement(self):
        self.assertEqual(step(5.,0.),(5.,0.))
        self.assertEqual(step(-5.,0.),(-5.,-0.))
        self.assertEqual(step(0.,2.),(0.,0.))
        self.assertAlmostEqual(step(1.,1e-12)[1]/1e-12,0.5,delta=1e-15)
        self.assertAlmostEqual(step(-2.,1e-12)[1],-1e-12,delta=1e-27)
        self.assertEqual(naive(1e-12),0.)
    def test_reject(self):
        for a in (inf,-inf,float('nan')):
            with self.assertRaises(ValueError): factors(a)
            with self.assertRaises(ValueError): step(a,0.)
