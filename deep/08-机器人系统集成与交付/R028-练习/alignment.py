"""Bounds for one segment of a synthetic affine clock relation. No real I/O."""
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction as Q
import unittest


@dataclass(frozen=True)
class Interval:
    lo: Q
    hi: Q
    def __post_init__(self):
        if self.lo > self.hi:
            raise ValueError("inverted interval")

    def subtract(self, other):
        return Interval(self.lo-other.hi, self.hi-other.lo)


@dataclass(frozen=True)
class Event:
    domain: str
    epoch: str
    ms: Q
    error: Q = Q(0)


@dataclass(frozen=True)
class Segment:
    left_x: Q
    left_y: Interval
    right_x: Q
    right_y: Interval
    source: tuple
    target: tuple
    extra_model_bound: Q = Q(0)

    def __post_init__(self):
        if self.left_x >= self.right_x or self.extra_model_bound<0:
            raise ValueError("invalid segment span or bound")
        if self.left_y.hi >= self.right_y.lo:
            raise ValueError("strict positive slope not supported for all endpoints")

    def bounds_in_target(self, event):
        if (event.domain,event.epoch)!=self.source:
            raise ValueError("wrong clock domain or source epoch")
        if event.error<0:
            raise ValueError("negative source uncertainty")
        a=event.ms-event.error
        b=event.ms+event.error
        if a<self.left_x or b>self.right_x:
            raise ValueError("outside bracket; no extrapolation authorized")
        wa=Q(a-self.left_x)/Q(self.right_x-self.left_x)
        wb=Q(b-self.left_x)/Q(self.right_x-self.left_x)
        lo=(1-wa)*self.left_y.lo+wa*self.right_y.lo-self.extra_model_bound
        hi=(1-wb)*self.left_y.hi+wb*self.right_y.hi+self.extra_model_bound
        return Interval(lo,hi)

    def age(self, source_event, target_event):
        if (target_event.domain,target_event.epoch)!=self.target:
            raise ValueError("wrong target clock domain or epoch")
        if target_event.error<0:
            raise ValueError("negative target uncertainty")
        target=Interval(target_event.ms-target_event.error,target_event.ms+target_event.error)
        return target.subtract(self.bounds_in_target(source_event))


class Result(Enum):
    CERTAIN_PASS="pass within age interval"
    CERTAIN_REJECT="outside age contract"
    UNRESOLVED="boundary overlap"


def age_gate(age, maximum):
    if maximum<0:
        raise ValueError("negative maximum age")
    if age.lo>=0 and age.hi<=maximum:
        return Result.CERTAIN_PASS
    if age.hi<0 or age.lo>maximum:
        return Result.CERTAIN_REJECT
    return Result.UNRESOLVED


def holdout_relation(predicted, observed):
    if observed.hi<predicted.lo or observed.lo>predicted.hi:
        return "disjoint"
    if predicted.lo<=observed.lo and observed.hi<=predicted.hi:
        return "covered"
    return "overlap"


def added_drift_ms(elapsed_ms, rate_ppm):
    if elapsed_ms<0 or rate_ppm<0:
        raise ValueError("elapsed time and drift bound must be nonnegative")
    return Q(elapsed_ms)*Q(rate_ppm)/1_000_000


def offset_from_exchange(t1,t2,t3,t4,forward,reverse):
    # Offset = B minus A, assuming common rate over this short teaching window.
    if t4<t1 or t3<t2 or forward.lo<0 or reverse.lo<0:
        raise ValueError("inconsistent local event order or path bounds")
    f=t2-t1
    r=t4-t3
    bound_f=Interval(f-forward.hi, f-forward.lo)
    bound_r=Interval(reverse.lo-r, reverse.hi-r)
    lo=max(bound_f.lo,bound_r.lo)
    hi=min(bound_f.hi,bound_r.hi)
    if lo>hi:
        raise ValueError("path bounds cannot explain observed timing")
    return Interval(lo,hi)


def experiment():
    return Segment(Q(1000),Interval(Q(4999),Q(5001)),
                   Q(3000),Interval(Q(7000),Q(7002)),
                   ("board","boot-A"),("host","boot-X"),Q(1,2))


class Relations(unittest.TestCase):
    def test_midpoint_bound_and_target_age(self):
        m=experiment()
        x=Event("board","boot-A",Q(2000))
        a=Event("host","boot-X",Q(6003))
        self.assertEqual(m.bounds_in_target(x),Interval(Q(5999),Q(6002)))
        self.assertEqual(m.age(x,a),Interval(Q(1),Q(4)))
        self.assertEqual(age_gate(m.age(x,a),4),Result.CERTAIN_PASS)
        self.assertEqual(age_gate(m.age(x,a),3),Result.UNRESOLVED)
        self.assertEqual(age_gate(m.age(x,a),0),Result.CERTAIN_REJECT)

    def test_cross_order_and_future_are_distinct(self):
        m=experiment()
        x=Event("board","boot-A",Q(2000))
        age=m.age(x,Event("host","boot-X",Q(6000)))
        self.assertEqual(age,Interval(Q(-2),Q(1)))
        self.assertEqual(age_gate(age,4),Result.UNRESOLVED)
        self.assertEqual(age_gate(m.age(x,Event("host","boot-X",Q(5998))),4),Result.CERTAIN_REJECT)

    def test_source_error_and_target_error_widen(self):
        m=experiment()
        x=Event("board","boot-A",Q(2000),Q(2))
        a=Event("host","boot-X",Q(6003),Q(1))
        self.assertEqual(m.age(x,a),Interval(Q(-2001,1000),Q(7001,1000)))

    def test_extrapolation_including_uncertain_window_is_rejected(self):
        m=experiment()
        with self.assertRaisesRegex(ValueError,"outside bracket"):
            m.bounds_in_target(Event("board","boot-A",Q(1000),Q(1)))
        with self.assertRaisesRegex(ValueError,"outside bracket"):
            m.bounds_in_target(Event("board","boot-A",Q(4000)))

    def test_equal_numbers_different_sources_and_reboots_are_rejected(self):
        m=experiment()
        with self.assertRaisesRegex(ValueError,"source epoch"):
            m.bounds_in_target(Event("board","boot-B",Q(2000)))
        with self.assertRaisesRegex(ValueError,"target clock"):
            m.age(Event("board","boot-A",Q(2000)),Event("wall","utc",Q(6003)))

    def test_two_way_exchange_does_not_identify_path_asymmetry(self):
        stamps=(100,109,112,117)  # f=9,r=5, residence=3, round trip path=14
        self.assertEqual(offset_from_exchange(*stamps,Interval(0,14),Interval(0,14)),
                         Interval(-5,9))
        self.assertEqual(offset_from_exchange(*stamps,Interval(7,7),Interval(7,7)),
                         Interval(2,2))
        self.assertEqual(offset_from_exchange(*stamps,Interval(5,5),Interval(9,9)),
                         Interval(4,4))
        with self.assertRaisesRegex(ValueError,"cannot explain"):
            offset_from_exchange(*stamps,Interval(5,5),Interval(5,5))

    def test_holdout_disjoint_overlap_and_covered_are_distinct(self):
        m=experiment()
        pred=m.bounds_in_target(Event("board","boot-A",2000))
        self.assertEqual(holdout_relation(pred,Interval(6004,6006)),"disjoint")
        self.assertEqual(holdout_relation(pred,Interval(6001,6005)),"overlap")
        self.assertEqual(holdout_relation(pred,Interval(Q(11999,2),Q(12003,2))),"covered")

    def test_drift_budget_has_time_units(self):
        self.assertEqual(added_drift_ms(20_000,30),Q(3,5))
        self.assertEqual(added_drift_ms(100_000,30),Q(3))
        self.assertEqual(Q(7,5)+added_drift_ms(20_000,30),Q(2))

    def test_bad_clock_segment_not_fitted_anyway(self):
        with self.assertRaisesRegex(ValueError,"positive slope"):
            Segment(0, Interval(1,3), 10, Interval(2,4),("a","b"),("c","d"))


if __name__=="__main__":
    unittest.main(verbosity=2)
