"""Only review fixed synthetic worksheet specimens. No I/O or actuator."""
from dataclasses import dataclass
from fractions import Fraction as F


def number(x):
    if type(x) not in (int, F):
        raise ValueError("exact paper quantities required")
    return F(x)


@dataclass(frozen=True)
class Spec:
    specimen: str
    contract: str
    width_hi: F
    offset_bound: F
    side_margin: F
    max_gap: F
    load_hi: F
    span_half: F
    com_bound: F
    mu_l: F | None
    mu_r: F | None
    max_normal: F


@dataclass(frozen=True)
class Window:
    left_open: F
    right_closed: F
    nonempty: bool


@dataclass(frozen=True)
class Sheet:
    gap: Window
    normal: Window | None
    reason: str


def to_sheet(c):
    w, e, t, g, p, a, x, n = map(number, (
        c.width_hi, c.offset_bound, c.side_margin, c.max_gap, c.load_hi,
        c.span_half, c.com_bound, c.max_normal))
    if (not c.specimen or c.contract != "worksheet-v1" or min(w, a, g) <= 0
            or min(e, t, p, x, n) < 0 or x > a):
        raise ValueError("unmatched worksheet definition")
    ml = number(c.mu_l) if c.mu_l is not None else None
    mr = number(c.mu_r) if c.mu_r is not None else None
    if any(v is not None and v < 0 for v in (ml, mr)):
        raise ValueError("negative synthetic friction")
    lo = w+2*(e+t)
    geom = Window(lo, g, lo < g)
    if ml is None or mr is None:
        return Sheet(geom, None, "missing_evidence")
    mu = min(ml, mr)
    if mu == 0:
        return Sheet(geom, None, "no_strict_bound")
    required = p*(a+x)/(2*a*mu)
    load = Window(required, n, required < n)
    reason = ("paper_window" if geom.nonempty and load.nonempty else
              "both_empty" if not geom.nonempty and not load.nonempty else
              "gap_empty" if not geom.nonempty else "normal_empty")
    return Sheet(geom, load, reason)
