"""Ideal symbolic bins, no electrical readings or devices."""
from dataclasses import dataclass
from fractions import Fraction


def _ratio(x):
    if type(x) not in (int, Fraction):
        raise ValueError("expected exact paper quantity")
    return Fraction(x)


@dataclass(frozen=True)
class PaperRange:
    bits: int
    lo: int | Fraction
    hi: int | Fraction

    def __post_init__(self):
        if type(self.bits) is not int or self.bits < 1 or _ratio(self.lo) >= _ratio(self.hi):
            raise ValueError("expected positive resolution and a nonempty paper span")

    @property
    def step(self):
        return (_ratio(self.hi) - _ratio(self.lo)) / (1 << self.bits)


@dataclass(frozen=True)
class Reading:
    state: str
    code: int | None = None


def encode(view, value, matched):
    if matched is not True:
        return Reading("unproved")
    delta = _ratio(value) - _ratio(view.lo)
    if delta < 0:
        return Reading("below")
    if value >= view.hi:
        return Reading("above-or-edge")
    return Reading("within", delta // view.step)


def bin_for(view, code):
    if type(code) is not int or not 0 <= code < 1 << view.bits:
        raise ValueError("invalid existing paper code")
    base = _ratio(view.lo) + code * view.step
    return base, base + view.step
