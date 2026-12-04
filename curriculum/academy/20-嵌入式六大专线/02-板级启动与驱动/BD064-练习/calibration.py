"""Fictional scoped affine evidence, no actual calibration or I/O."""
from dataclasses import dataclass
from fractions import Fraction


def _exact(v):
    if type(v) not in (int, Fraction):
        raise ValueError("expected an exact paper quantity")
    return Fraction(v)


@dataclass(frozen=True)
class Witness:
    scope: str
    x: int | Fraction
    raw: int | Fraction

    def __post_init__(self):
        if not self.scope:
            raise ValueError("expected a named paper scope")
        _exact(self.x)
        _exact(self.raw)


@dataclass(frozen=True)
class Fit:
    scope: str
    slope: Fraction
    offset: Fraction
    x_domain: tuple[Fraction, Fraction]


def identify(scope, a, b):
    if not scope or a.scope != scope or b.scope != scope or a.x == b.x:
        return None
    lo, hi = sorted((a, b), key=lambda w: w.x)
    x1, x2 = _exact(lo.x), _exact(hi.x)
    slope = (_exact(hi.raw) - _exact(lo.raw)) / (x2-x1)
    if slope <= 0:
        return None
    return Fit(scope, slope, _exact(lo.raw)-slope*x1, (x1, x2))


def invert(scope, fit, raw):
    if not scope or fit is None or fit.scope != scope:
        return None
    x = (_exact(raw)-fit.offset) / fit.slope
    return x if fit.x_domain[0] <= x <= fit.x_domain[1] else None


def residual(scope, fit, witness):
    if (not scope or fit is None or fit.scope != scope or witness.scope != scope
            or not fit.x_domain[0] <= witness.x <= fit.x_domain[1]):
        return None
    return _exact(witness.raw) - (fit.offset + fit.slope*witness.x)
