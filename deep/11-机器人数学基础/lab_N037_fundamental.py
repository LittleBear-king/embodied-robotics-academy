"""Fundamental-theorem teaching fixture, exact rational offline arithmetic."""
from fractions import Fraction as Q
import unittest


GRID=((Q(0),Q(1)),(Q(2),Q(3)),(Q(4),Q(1)),(Q(5),Q(1)))


def rate(t):
    t=Q(t)
    if not 0<=t<=5:
        raise ValueError("outside synthetic domain")
    if t<=2:
        return 1+t
    if t<=4:
        return 5-t
    return Q(1)


def accumulation(t):
    t=Q(t)
    if not 0<=t<=5:
        raise ValueError("outside synthetic domain")
    if t<=2:
        return t+t*t/2
    if t<=4:
        h=t-2
        return 4+3*h-h*h/2
    return 8+t-4


def area(a,b):
    a,b=Q(a),Q(b)
    if not 0<=a<=b<=5:
        raise ValueError("window outside synthetic domain or reversed")
    out=Q(0)
    for (t,u),(s,v) in zip(GRID,GRID[1:]):
        lo,hi=max(a,t),min(b,s)
        if lo<hi:
            vl=u+(v-u)*(lo-t)/(s-t)
            vh=u+(v-u)*(hi-t)/(s-t)
            out+=(vl+vh)*(hi-lo)/2
    return out


def secant(fn,t,h):
    return (fn(t+h)-fn(t))/h


def jump_rate(t,point_value):
    if t==2:
        return Q(point_value)
    return Q(1) if t<2 else Q(3)


def jump_acc(t):
    return min(Q(t),Q(2))+3*max(Q(0),Q(t)-2)


class Lab(unittest.TestCase):
    def test_fundamental_theorem_evaluation_against_geometry(self):
        self.assertEqual((accumulation(0),accumulation(2),accumulation(4),
                          accumulation(5)),(0,4,8,9))
        self.assertEqual(area(1,Q(9,2)),7)
        for a,b in ((0,5),(1,Q(9,2)),(Q(3,2),Q(7,2)),(2,2),(4,5)):
            self.assertEqual(area(a,b),accumulation(b)-accumulation(a))

    def test_secants_limit_to_rate_inside_and_at_join(self):
        for h in (Q(1,8),Q(1,32),Q(1,128)):
            self.assertEqual(secant(accumulation,1,h),2+h/2)
            self.assertEqual(secant(accumulation,1,-h),2-h/2)
            self.assertEqual(secant(accumulation,2,h),3-h/2)
            self.assertEqual(secant(accumulation,2,-h),3-h/2)
            self.assertEqual((rate(2+h)-rate(2))/h,-1)
            self.assertEqual((rate(2-h)-rate(2))/(-h),1)
            self.assertEqual((secant(accumulation,4,-h),secant(accumulation,4,h)),
                             (1+h/2,1))

    def test_initial_level_adds_not_changes_difference(self):
        s=lambda t: 7+accumulation(t)
        b=lambda t: 23+accumulation(t)
        self.assertEqual((s(0),s(5),b(5)),(7,16,32))
        self.assertEqual(s(5)-s(1),b(5)-b(1))
        self.assertEqual(s(5)-s(1),area(1,5))
        self.assertEqual(secant(s,2,Q(1,8)),secant(b,2,Q(1,8)))

    def test_jump_rate_has_continuous_accumulation_but_two_slopes(self):
        for value in (1,2,3,9):
            self.assertEqual(jump_rate(2,value),value)
            self.assertEqual(jump_acc(2),2)
            for h in (Q(1,8),Q(1,32)):
                self.assertEqual((secant(jump_acc,2,-h),secant(jump_acc,2,h)),(1,3))
                self.assertEqual((jump_rate(2-h,value),jump_rate(2+h,value)),(1,3))

    def test_unmodelled_reset_does_not_follow_rate_only_integral(self):
        logged=lambda t: 7+accumulation(t)-(5 if t>=3 else 0)
        self.assertEqual(logged(5)-logged(0),4)
        self.assertEqual(area(0,5),9)
        self.assertEqual(logged(5)-logged(0)-area(0,5),-5)
        self.assertEqual(logged(2)-logged(1),area(1,2))

    def test_domain_ui_and_degenerate_time(self):
        with self.assertRaises(ValueError):
            area(2,1)
        with self.assertRaises(ValueError):
            area(0,6)
        with self.assertRaises(ValueError):
            accumulation(-1)
        self.assertEqual(area(5,5),0)


if __name__=="__main__":
    print("synthetic segment accumulation",tuple(accumulation(x) for x in (0,2,4,5)),
          "initial 7 ->",7+accumulation(5),"cross-join window area",area(1,Q(9,2)),
          flush=True)
    unittest.main(verbosity=2)
