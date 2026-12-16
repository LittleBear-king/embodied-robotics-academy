"""Finite fictional repeated paper scores; no external data, device, or network I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction as F


@dataclass(frozen=True)
class Contract:
    scope: str
    reading_rule: str
    unit: str
    reference_epoch: str
    observation_window: str


BASE = Contract("paper-case-1", "count-first-mark", "paper-unit", "epoch-1", "fixed-window")


def centered(a):
    mu = mean(a)
    return tuple(F(x) - mu for x in a)


def verify(ok, message):
    if not ok:
        raise RuntimeError(message)


def panel(name, lhs, rhs, expected):
    if not lhs or len(lhs) != len(rhs):
        raise ValueError("panels must be complete matched finite worlds")
    p, q = centered(lhs), centered(rhs)
    v0, v1 = mean(x*x for x in p), mean(x*x for x in q)
    c01 = mean([x*y for x, y in zip(p, q, strict=True)])
    algebra = v0 + v1 - 2*c01
    delta = tuple(y-x for x, y in zip(lhs, rhs, strict=True))
    mu = mean(delta)
    direct = mean(tuple((F(z)-mu)**2 for z in delta))
    verify((v0, v1, c01, direct, mu) == expected and direct == algebra, name)
    print(f"{name}: v0={v0}, v1={v1}, cov={c01}, vdelta={direct}, mean_delta={mu}")


def mean(values):
    vals = tuple(map(F, values))
    if not vals:
        raise ValueError("empty finite panel")
    return sum(vals, start=F(0)) / len(vals)


panel("shared-offset", (9, 11), (6, 8), (1, 1, 1, 0, -3))
panel("opposite-offset", (9, 11), (8, 6), (1, 1, -1, 4, -3))
panel("crossed-offset", (9, 9, 11, 11), (6, 8, 6, 8), (1, 1, 0, 2, -3))
panel("extra-after-fixed-bias", (9, 11), (8, 10), (1, 1, 1, 0, -1))


def guarded(before_contract, after_contract, before, after, bias_cap, threshold):
    if before_contract != after_contract:
        return "INCOMPARABLE", None
    if bias_cap < 0:
        raise ValueError("negative bias bound")
    d = F(after) - F(before)
    interval = (d-F(bias_cap), d+F(bias_cap))
    lo, hi = interval
    return ("GUARDED_PAPER_REDUCTION" if hi <= -F(threshold) else "UNRESOLVED"), interval


cases = (
    ("exact-paper-bound", BASE, 10, 7, 1, 2, ("GUARDED_PAPER_REDUCTION", (F(-4), F(-2)))),
    ("unresolved-larger-bound", BASE, 10, 7, 2, 2, ("UNRESOLVED", (F(-5), F(-1)))),
    ("different-read-rule", replace(BASE, reading_rule="count-latest-mark"), 10, 7, 1, 2,
     ("INCOMPARABLE", None)),
    ("different-reference-epoch", replace(BASE, reference_epoch="epoch-2"), 10, 7, 1, 2,
     ("INCOMPARABLE", None)),
    ("different-window", replace(BASE, observation_window="other-window"), 10, 7, 1, 2,
     ("INCOMPARABLE", None)),
)
for name, cfg, before, after, cap, threshold, expected in cases:
    state, bounds = guarded(BASE, cfg, before, after, cap, threshold)
    verify((state, bounds) == expected, name)
    pretty = "none" if bounds is None else ",".join(str(x) for x in bounds)
    print(f"{name}: {state}; interval={pretty}")
