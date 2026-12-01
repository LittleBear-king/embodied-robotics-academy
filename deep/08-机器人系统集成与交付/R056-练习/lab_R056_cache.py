"""Paper scalar history, no ROS, real time, device, or runtime."""
from dataclasses import dataclass
from fractions import Fraction as Q
import unittest


@dataclass(frozen=True)
class Buffer:
    epoch: str
    clock: str
    points: tuple


def lookup(buf, t, *, now, epoch, clock, max_age):
    if max_age < 0 or any(a[0]>=b[0] for a,b in zip(buf.points,buf.points[1:])):
        raise ValueError("invalid synthetic history")
    if buf.epoch != epoch:
        return "epoch_mismatch", None
    if buf.clock != clock:
        return "clock_mismatch", None
    if not buf.points:
        return "empty", None
    first,last=buf.points[0][0],buf.points[-1][0]
    if last>now:
        return "future_observation", None
    if t<first:
        return "older_than_history", None
    if t>last:
        return "ahead_of_history", None
    if now-last>max_age:
        return "stale_latest", None
    for p,v in buf.points:
        if p==t:
            return "exact",Q(v)
    for (a,x),(b,y) in zip(buf.points,buf.points[1:]):
        if a<t<b:
            return "interpolated",Q(x)+Q(t-a,b-a)*(y-x)
    raise AssertionError("bounded nonempty history must cover query")


BUF=Buffer("S1","clock-A",((10,2),(14,10),(18,18)))
KW=dict(now=20,epoch="S1",clock="clock-A",max_age=2)


class Tests(unittest.TestCase):
    def test_same_alarm_independent_causes(self):
        self.assertEqual(lookup(BUF,9,**KW),("older_than_history",None))
        self.assertEqual(lookup(BUF,19,**KW),("ahead_of_history",None))
        self.assertEqual(lookup(BUF,14,**{**KW,"now":22}),("stale_latest",None))

    def test_bounded_interpolate_not_latest(self):
        self.assertEqual(lookup(BUF,13,**KW),("interpolated",8))
        self.assertEqual(lookup(BUF,18,**KW),("exact",18))
        self.assertEqual(lookup(BUF,10,**KW),("exact",2))

    def test_session_and_domain_before_arithmetic(self):
        self.assertEqual(lookup(BUF,14,**{**KW,"epoch":"S2"}),("epoch_mismatch",None))
        self.assertEqual(lookup(BUF,14,**{**KW,"clock":"clock-B"}),("clock_mismatch",None))

    def test_future_observation_not_fresh(self):
        self.assertEqual(lookup(BUF,14,**{**KW,"now":17}),("future_observation",None))

    def test_empty_and_bad_order(self):
        self.assertEqual(lookup(Buffer("S1","clock-A",()),14,**KW),("empty",None))
        with self.assertRaises(ValueError):
            lookup(Buffer("S1","clock-A",((13,2),(13,3))),14,**KW)


if __name__=="__main__":
    unittest.main(verbosity=2)
