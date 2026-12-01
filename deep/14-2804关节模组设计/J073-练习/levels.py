"""Synthetic level comparison, not hardware, modelling or manufacturing approval."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class PaperContact:
    gap: F
    slope: F


def ideal(input_angle, input_torque, ratio):
    if ratio <= 0:
        raise ValueError("positive ideal ratio required")
    return input_angle / ratio, ratio * input_torque


def compliant(delta, gap, slope):
    if gap < 0 or slope <= 0:
        raise ValueError("invalid paper clearance or compliance")
    excess = max(F(0), abs(delta) - gap)
    return (1 if delta >= 0 else -1) * slope * excess, slope * excess**2 / 2


def contact_proxy(delta, pairs):
    terms = [compliant(delta, p.gap, p.slope) for p in pairs]
    return tuple(t for t, e in terms), sum(e for t, e in terms)


PAIRS = (PaperContact(F(1, 20), F(10)), PaperContact(F(1, 10), F(20)))


if __name__ == "__main__":
    print("PAPER HIERARCHY ONLY")
    print("ideal angle, torque", ideal(F(1, 2), F(1, 4), F(4)))
    for d in (F(0), F(3, 40), F(1, 10), F(3, 20), F(-3, 20)):
        print(d, "lumped", compliant(d, PAIRS[0].gap, PAIRS[0].slope),
              "pair proxy", contact_proxy(d, PAIRS))
