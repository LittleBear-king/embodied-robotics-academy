"""Symbolic rail and span geometry. No PWM signal, gate or device interface."""
from fractions import Fraction as F
from itertools import combinations


def geometry(phase, rail):
    if len(phase) != 3 or any(not isinstance(x, F) for x in phase):
        raise ValueError("exact paper phase values required")
    if not isinstance(rail, F) or rail <= 0:
        raise ValueError("positive paper rail required")
    if sum(phase) != 0:
        raise ValueError("input must use the declared zero-mean representative")
    lower = -rail/2 - min(phase)
    upper = rail/2 - max(phase)
    center = -(min(phase) + max(phase))/2
    spread = max(phase) - min(phase)
    return {"offset_interval": (lower, upper) if lower <= upper else None,
            "headroom": rail-spread,
            "paper_balanced_center": center,
            "radial_fraction": min(F(1), rail/spread) if spread else F(1)}


def pair_spread(phase):
    return max(abs(a-b) for a, b in combinations(phase, 2))


if __name__ == "__main__":
    print("PAPER GEOMETRY. No modulation command output.")
    for phase in ((2, -1, -1), (2, 0, -2), (3, -1, -2)):
        x = tuple(map(F, phase))
        print(phase, geometry(x, F(4)), "independent span", pair_spread(x))
