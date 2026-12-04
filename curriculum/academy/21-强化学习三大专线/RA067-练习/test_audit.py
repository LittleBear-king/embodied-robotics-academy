import math
import unittest
from itertools import product
from audit import log_jacobian,log_from_latent,log_from_action,log_prior,simpson,cdf,mass_report

class Test(unittest.TestCase):
    def test_midrange_jacobian(self):
        for i in range(-30,31):
            u=i/10
            self.assertAlmostEqual(log_jacobian(u),math.log1p(-math.tanh(u)**2),places=12)
    def test_extreme_but_finite(self):
        u,v=20.0,30.0
        self.assertEqual(math.tanh(u),math.tanh(v))
        self.assertAlmostEqual(log_jacobian(u)-log_jacobian(v),20.0)
        for t in (-1000.,-30.,30.,1000.):
            self.assertTrue(math.isfinite(log_from_latent(t,0.,1.,3.)))
            self.assertEqual(log_jacobian(t),log_jacobian(-t))
    def test_integral_vs_probability(self):
        self.assertEqual(len(mass_report()),5)
        for direct,integrated in mass_report():
            self.assertAlmostEqual(direct,integrated,places=9)
        exact=math.erf(math.atanh(.9)/math.sqrt(2))
        self.assertAlmostEqual(simpson(lambda y:math.exp(log_from_action(y,0,1)),-.9,.9),exact,places=8)
        wrong=simpson(lambda y:math.exp(log_prior(math.atanh(y),0,1)),-.9,.9)
        self.assertGreater(exact-wrong,.25)
    def test_affine_and_two_dim_product(self):
        for u,b,s in product((-.7,.0,.8),(-2.,4.),(.2,3.)):
            self.assertAlmostEqual(log_from_action(b+s*math.tanh(u),.2,.9,b,s),
                log_from_latent(u,.2,.9)-math.log(s),places=12)
        pair=(log_from_latent(.2,0,1)-log_from_latent(.2,0,1,2),
              log_from_latent(-.5,.2,.8)-log_from_latent(-.5,.2,.8,3))
        self.assertAlmostEqual(sum(pair),math.log(6))
    def test_wrong_version_and_mixed_boundary(self):
        for a in (-2.,4.,4.1,float("nan")):
            with self.assertRaises(ValueError):log_from_action(a,0,1,1,3)
        with self.assertRaises(ValueError):log_from_latent(0,0,0)
        with self.assertRaises(ValueError):log_from_latent(0,0,1,-3)
        upper=1-cdf(math.atanh(.8),0,1)
        self.assertTrue(.135<upper<.137)
    def test_two_distinct_derivatives(self):
        mu,sigma,eps=.3,.8,.6;u=mu+sigma*eps;a=math.tanh(u);h=1e-5
        fixed=(log_from_action(a,mu+h,sigma)-log_from_action(a,mu-h,sigma))/(2*h)
        path=(log_from_latent(u+h,mu+h,sigma)-log_from_latent(u-h,mu-h,sigma))/(2*h)
        self.assertAlmostEqual(fixed,(u-mu)/sigma**2,places=8)
        self.assertAlmostEqual(path,2*math.tanh(u),places=8)
        self.assertGreater(abs(fixed-path),.2)
if __name__=='__main__':unittest.main()
