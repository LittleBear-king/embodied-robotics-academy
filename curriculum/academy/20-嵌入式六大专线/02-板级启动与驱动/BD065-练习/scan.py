"""Pure fictional channel windows. No devices, inputs, or clocks."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Sample:
    scope: str
    scan: int
    channel: str
    lo: int
    hi: int

    def __post_init__(self):
        if (not self.scope or not self.channel
                or any(type(n) is not int for n in (self.scan, self.lo, self.hi))
                or self.scan < 0 or self.lo > self.hi):
            raise ValueError("invalid fictional sample")


def skew(a, b):
    if (a is None or b is None or (a.scope, a.scan) != (b.scope, b.scan)
            or a.channel == b.channel):
        return None
    return b.lo-a.hi, b.hi-a.lo


def accept(interval, cap):
    if type(cap) not in (int, Fraction) or cap < 0:
        raise ValueError("invalid paper tolerance")
    if interval is None:
        return "unproved"
    lo, hi = interval
    if -cap <= lo <= hi <= cap:
        return "within"
    if hi < -cap or lo > cap:
        return "outside"
    return "undetermined"


def turns(interval, rate):
    if type(rate) not in (int, Fraction) or rate <= 0:
        raise ValueError("expected positive exact paper rate")
    if interval is None:
        return None
    return tuple(Fraction(mark)*Fraction(rate) for mark in interval)
