"""Pure mathematical triples, no devices, files, or external data."""
from fractions import Fraction as F
from itertools import product
from math import sqrt
import unittest

R3 = sqrt(3)
S = sqrt(F(3,2))


def amplitude(x):
    if len(x) != 3 or any(type(v) not in (int,F) for v in x):
        raise ValueError("exact rational triple")
    a,b,c = map(F,x)
    z = (a+b+c)/3
    # Store beta as beta*sqrt(3), keeping all arithmetic rational.
    return a-z,b-c,z


def inverse_amp(y):
    a,beta3,z = y
    return a+z, z-a/2+beta3/2, z-a/2-beta3/2


def orthogonal(x):
    a,beta3,z = amplitude(x)
    return S*a,S*beta3/R3,R3*z


def exact_dot_from_amp(x,y):
    a,b,z = amplitude(x)
    c,d,w = amplitude(y)
    return F(3,2)*(a*c+b*d/3)+3*z*w


class Lab(unittest.TestCase):
    def test_gold(self):
        self.assertEqual(amplitude((2,-1,-1)), (2,0,0))
        self.assertEqual(amplitude((0,1,-1)), (0,2,0))
        self.assertEqual(amplitude((3,0,0)), (2,0,1))
        self.assertEqual(amplitude((1,1,1)), (0,0,1))
        self.assertEqual(exact_dot_from_amp((1,1,1),(2,2,2)), 6)
        u,i = (3,0,0),(0,1,-1)
        self.assertEqual(exact_dot_from_amp(u,i), 0)
        self.assertEqual(exact_dot_from_amp((2,-1,-1),(4,-2,-2)), 12)
        self.assertNotEqual(amplitude((2,-1,-1))[0]*amplitude((4,-2,-2))[0],12)
        for x in ((0,1), (0,1,True), (0,1,0.5), (0,1,2,3)):
            with self.assertRaises(ValueError):
                amplitude(x)

    def test_independent_basis(self):
        basis = ((2/sqrt(6),-1/sqrt(6),-1/sqrt(6)),
                 (0,1/sqrt(2),-1/sqrt(2)),
                 (1/R3,1/R3,1/R3))
        n = 0
        for x in product(range(-2,3), repeat=3):
            q = orthogonal(x)
            calc = tuple(sum(u*v for u,v in zip(x,e)) for e in basis)
            for z,w in zip(q,calc):
                self.assertAlmostEqual(z,w,places=12)
            self.assertEqual(inverse_amp(amplitude(x)),x)
            for y in product((-1,0,1),repeat=3):
                direct = sum(a*b for a,b in zip(x,y))
                self.assertEqual(exact_dot_from_amp(x,y),direct)
                self.assertAlmostEqual(sum(a*b for a,b in zip(q,orthogonal(y))),direct,places=11)
                n += 1
        self.assertEqual(n,3375)


if __name__ == "__main__":
    unittest.main()
