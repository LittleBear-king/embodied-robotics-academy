from fractions import Fraction as Q
from itertools import product
from math import comb
import unittest
from smooth_model import state,jerk_energy,peak_accel_squared,spectrum

def derivative_controls(n, order):
    c=[Q(i>n//2) for i in range(n+1)]
    for degree in range(n,n-order,-1):
        c=[degree*(right-left) for left,right in zip(c,c[1:])]
    return c

def value(n,order,u):
    c=derivative_controls(n,order)
    m=len(c)-1
    return sum(x*comb(m,i)*u**i*(1-u)**(m-i) for i,x in enumerate(c))

class Review(unittest.TestCase):
    def test_independent_bernstein_grid(self):
        count=0
        for degree,L,T,i in product((5,7),(Q(1),Q(3,2)),(Q(1),Q(2),Q(3,2)),range(33)):
            u=Q(i,32)
            want=tuple(value(degree,k,u)*L/T**k for k in range(4))
            self.assertEqual(state(degree,L,T,u),want)
            count+=1
        self.assertEqual(count,396)

    def test_exact_energies_and_continuous_peaks(self):
        for degree in (5,7):
            c=derivative_controls(degree,3)
            m=len(c)-1
            energy=sum(x*y*Q(comb(m,i)*comb(m,j),(2*m+1)*comb(2*m,i+j))
                       for i,x in enumerate(c) for j,y in enumerate(c))
            self.assertEqual(jerk_energy(degree,1,1),energy)
            power=degree-3
            q=Q(power,4*(1+power))
            multiplicative=60 if degree==5 else 420
            self.assertEqual(peak_accel_squared(degree,1,1),multiplicative**2*q**power*(1-4*q))
        self.assertEqual((jerk_energy(5,1,1),jerk_energy(7,1,1)),(720,1120))
        self.assertEqual((state(5,1,1,0)[3],state(7,1,1,0)[3]),(60,0))

    def test_spectral_oracle_and_golden_bins(self):
        for degree,n in product((5,7),(4,8,12,16,32)):
            levels=[value(degree,2,Q(i,n)) for i in range(n)]
            g=[sum(levels[j::4]) for j in range(4)]
            expected=((0,sum(g)/n,Q(0)),
                      (n//4,(g[0]-g[2])/n,(g[3]-g[1])/n),
                      (n//2,(g[0]+g[2]-g[1]-g[3])/n,Q(0)))
            self.assertEqual(spectrum(degree,1,1,n),expected)
        self.assertEqual(spectrum(5,1,1,8)[1],(2,0,Q(-45,128)))
        self.assertEqual(spectrum(7,1,1,8)[1],(2,0,Q(4095,8192)))

    def test_bad_shapes_and_samples(self):
        for bad in ((3,1,1,0),(5,0,1,0),(5,1,0,0),(5,1,1,Q(-1,2)),(5,1,1,0.5),(5,True,1,0)):
            with self.assertRaises(ValueError):
                state(*bad)
        for N in (0,6,68,True):
            with self.assertRaises(ValueError):
                spectrum(5,1,1,N)

if __name__ == "__main__":
    unittest.main()
