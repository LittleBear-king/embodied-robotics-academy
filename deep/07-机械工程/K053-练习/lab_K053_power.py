"""Paper power ledger; no motors, tool control or device ratings."""
from fractions import Fraction as Q
import unittest


def transfer(flow, w, t, n, efficiency):
    w,t,n,efficiency=map(Q,(w,t,n,efficiency))
    if flow not in ("motor_to_load","load_to_motor") or not n or not 0<efficiency<=1 or w*t<=0:
        raise ValueError("not a supported flowing paper case")
    downstream=w/n if flow=="motor_to_load" else w*n
    delivered=w*t*efficiency
    return downstream, delivered/downstream, delivered, w*t-delivered


def kinetic(j,n,w_motor):
    j,n,w_motor=map(Q,(j,n,w_motor))
    if not n or j<0:
        raise ValueError("invalid inertia or ratio")
    j_motor=j/(n*n)
    return j_motor,(j_motor*w_motor**2)/2,(j*(w_motor/n)**2)/2


class Checks(unittest.TestCase):
    def test_forward_and_reverse_are_distinct(self):
        forward=transfer("motor_to_load",60,Q(1,5),6,Q(3,4))
        reverse=transfer("load_to_motor",10,Q(6,5),6,Q(2,3))
        self.assertEqual(forward,(10,Q(9,10),9,3))
        self.assertEqual(reverse,(60,Q(2,15),8,4))

    def test_turning_direction_not_power_direction(self):
        for label,w,t in (("motor_to_load",60,Q(1,5)),("load_to_motor",10,Q(6,5))):
            a=transfer(label,w,t,6,Q(3,4))
            b=transfer(label,-w,-t,6,Q(3,4))
            self.assertEqual((-a[0],-a[1],a[2],a[3]),b)
            self.assertEqual(a[0]*a[1],a[2])
            self.assertEqual(a[2]+a[3],w*t)

    def test_reference_and_ideal_energy(self):
        self.assertEqual(kinetic(Q(9,125),6,60),(Q(1,500),Q(18,5),Q(18,5)))
        self.assertEqual(kinetic(Q(9,125),-6,60),kinetic(Q(9,125),6,60))

    def test_reverse_not_reciprocal_efficiency(self):
        with self.assertRaises(ValueError):
            transfer("load_to_motor",10,Q(6,5),6,Q(4,3))

    def test_stall_outside_power_model(self):
        for w,t in ((0,100),(1,-1)):
            with self.assertRaises(ValueError):
                transfer("motor_to_load",w,t,6,1)


if __name__=="__main__":
    unittest.main(verbosity=2)
