"""Fictional period constraint lines; no hardware or system operations."""
from dataclasses import dataclass
from fractions import Fraction


def _positive(value):
    return type(value) in (int, Fraction) and value > 0


@dataclass(frozen=True)
class Leg:
    label: str
    share: Fraction | int | None
    need: Fraction | int | None

    def __post_init__(self):
        if (not self.label or (self.share is not None and
                               (not _positive(self.share) or self.share > 1))
                or (self.need is not None and not _positive(self.need))):
            raise ValueError("expected named paper budget with positive bounds")


@dataclass(frozen=True)
class Budget:
    known_period_floor: Fraction | None
    complete_rate_ceiling: Fraction | None
    active: tuple[str, ...]
    unresolved: tuple[str, ...]


def summarize(legs):
    labels = set()
    lower = {}
    missing = []
    for leg in legs:
        if leg.label in labels:
            raise ValueError("expected unique labels")
        labels.add(leg.label)
        if leg.share is None or leg.need is None:
            missing.append(leg.label)
        else:
            lower[leg.label] = Fraction(leg.need) / Fraction(leg.share)
    floor = max(lower.values(), default=None)
    rate = None if floor is None or missing else 1/floor
    return Budget(floor, rate, tuple(k for k, v in lower.items() if v == floor),
                  tuple(missing))


def feasible(legs, period):
    if not _positive(period):
        raise ValueError("expected a positive paper period")
    result = summarize(legs)
    if result.known_period_floor is not None and period < result.known_period_floor:
        return "outside"
    if result.complete_rate_ceiling is None:
        return "undetermined"
    return "covered"
