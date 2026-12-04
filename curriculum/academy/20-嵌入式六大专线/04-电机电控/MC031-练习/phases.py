"""Neutral mathematical sine table; no data leaves the process."""
from fractions import Fraction as F
import math
import unittest

# Pair (p,q) denotes p + q*sqrt(3); table stores twice the unit sine.
WAVE2 = ((0,0),(1,0),(0,1),(2,0),(0,1),(1,0),
         (0,0),(-1,0),(0,-1),(-2,0),(0,-1),(-1,0))


def row(k, amplitude, order="ABC"):
    if type(k) is not int or type(amplitude) not in (int,F) or amplitude < 0:
        raise ValueError("domain")
    if order not in ("ABC","ACB"):
        raise ValueError("order")
    offset = (0,-4,4) if order == "ABC" else (0,4,-4)
    return tuple(tuple(F(coef)*amplitude/2 for coef in WAVE2[(k+d)%12]) for d in offset)


def signature(values):
    total = tuple(sum(component) for component in zip(*values))
    square = (sum(p*p+3*q*q for p,q in values),sum(2*p*q for p,q in values))
    return total,square


class Lab(unittest.TestCase):
    def test_gold_and_faults(self):
        self.assertEqual(row(0,2), ((0,0),(0,-1),(0,1)))
        self.assertEqual(row(1,2), ((1,0),(-2,0),(1,0)))
        self.assertEqual(row(3,2), ((2,0),(-1,0),(-1,0)))
        r = row(0,2)
        self.assertEqual(row(0,2,"ACB"), (r[0],r[2],r[1]))
        self.assertEqual(signature(row(0,2,"ACB")), signature(r))
        self.assertNotEqual(signature((r[0],r[1],(0,2)))[0],(0,0))
        r = row(3,2)
        offset = tuple((p+1,q) for p,q in r)
        self.assertEqual(signature(offset), ((3,0),(9,0)))

    def test_trig_and_exact_invariants(self):
        covered = 0
        for a in (0,F(1,3),1,F(7,2),5):
            for order, angle_offsets in (("ABC",(0,-120,120)),("ACB",(0,120,-120))):
                for k in range(-24,37):
                    values = row(k,a,order)
                    for (p,q), offset in zip(values,angle_offsets):
                        reference = float(a)*math.sin(math.radians(30*k+offset))
                        self.assertAlmostEqual(float(p)+float(q)*math.sqrt(3), reference, places=11)
                    self.assertEqual(signature(values), ((0,0),(F(3,2)*a*a,0)))
                    self.assertEqual(row(k+12,a,order), values)
                    self.assertEqual(row(k+6,a,order),tuple((-p,-q) for p,q in values))
                    covered += 1
        self.assertEqual(covered,610)

    def test_invalid(self):
        for args in ((True,1),(1,True),(1,-1),(1,0.5),(1,2,"CAB")):
            with self.assertRaises(ValueError):
                row(*args)


if __name__ == "__main__":
    unittest.main()
