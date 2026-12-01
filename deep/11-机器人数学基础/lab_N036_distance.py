"""Synthetic scalar motion, exact piecewise-linear area, no device I/O."""
from fractions import Fraction as Q
import unittest


TRACE=((Q(0),Q(0)),(Q(2),Q(2)),(Q(3),Q(2)),(Q(7),Q(-2)))


def blocks(points):
    points=tuple((Q(t),Q(v)) for t,v in points)
    if len(points)<2 or any(b[0]<=a[0] for a,b in zip(points,points[1:])):
        raise ValueError("strictly increasing time required")
    return tuple(zip(points,points[1:]))


def velocity(t,points=TRACE):
    t=Q(t)
    for (a,u),(b,v) in blocks(points):
        if a<=t<=b:
            return u+(v-u)*(t-a)/(b-a)
    raise ValueError("outside declared time domain")


def integrate(a,b,points=TRACE):
    a,b=Q(a),Q(b)
    pairs=blocks(points)
    if not pairs[0][0][0]<=a<=b<=pairs[-1][1][0]:
        raise ValueError("ordered window inside declared domain required")
    signed=distance=Q(0)
    for (t0,u),(t1,v) in pairs:
        l,r=max(a,t0),min(b,t1)
        if l>=r:
            continue
        vl=u+(v-u)*(l-t0)/(t1-t0)
        vr=u+(v-u)*(r-t0)/(t1-t0)
        signed+=(vl+vr)*(r-l)/2
        if vl*vr<0:
            mid=l+(r-l)*abs(vl)/(abs(vl)+abs(vr))
            distance+=(abs(vl)*(mid-l)+abs(vr)*(r-mid))/2
        else:
            distance+=(abs(vl)+abs(vr))*(r-l)/2
    return signed,distance


def left_sum(a,b,n,absolute=False):
    a,b=Q(a),Q(b)
    if not n>0 or a>b:
        raise ValueError("positive partition count and ordered times required")
    dt=(b-a)/n
    data=(velocity(a+i*dt) for i in range(n))
    return dt*sum((abs(v) if absolute else v for v in data),Q(0))


class Lab(unittest.TestCase):
    def test_manual_triangle_and_rectangle(self):
        self.assertEqual([integrate(a,b) for a,b in ((0,2),(2,3),(3,5),(5,7))],
                         [(2,2),(2,2),(2,2),(-2,2)])
        self.assertEqual(integrate(0,7),(4,8))

    def test_zero_crossing_must_be_split_for_distance(self):
        self.assertEqual(velocity(5),0)
        self.assertEqual(integrate(3,7),(0,4))
        naive_abs_trap=(abs(velocity(3))+abs(velocity(7)))*(7-3)/2
        self.assertEqual(naive_abs_trap,8)
        self.assertNotEqual(naive_abs_trap,integrate(3,7)[1])

    def test_intermediate_cut_and_initial_state(self):
        self.assertEqual(integrate(1,3),(Q(7,2),Q(7,2)))
        self.assertEqual(integrate(4,6),(0,1))
        self.assertEqual(integrate(3,3),(0,0))
        self.assertEqual(11+integrate(0,7)[0],15)

    def test_off_grid_left_sum_with_proven_lipschitz_bound(self):
        for n in (7,17,77,201):
            dt=Q(7,n)
            for absolute,target in ((False,4),(True,8)):
                self.assertLessEqual(abs(left_sum(0,7,n,absolute)-target),7*dt/2)
        self.assertNotEqual(left_sum(0,7,17),4)

    def test_time_and_velocity_unit_change(self):
        # seconds->ms; m/s->m/ms, actual distance in m unchanged.
        scaled=tuple((1000*t,v/1000) for t,v in TRACE)
        self.assertEqual(integrate(0,7000,scaled),(4,8))

    def test_domain_and_timestamp_guards(self):
        for pair in ((-1,7),(0,8),(4,2)):
            with self.assertRaises(ValueError):
                integrate(*pair)
        with self.assertRaises(ValueError):
            integrate(0,1,((0,0),(0,1),(1,2)))
        with self.assertRaises(ValueError):
            integrate(0,1,((0,0),(2,1),(1,1)))


if __name__=="__main__":
    print("synthetic only: shift and distance",integrate(0,7),
          "return segment",integrate(5,7),"left 17",left_sum(0,7,17),flush=True)
    unittest.main(verbosity=2)
