"""Paper limiter accounting only; never produces device commands."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Row:
    error: F
    thermal_class: str


CAPS = {"paper_normal": F(2), "paper_derated": F(1, 2)}


def simulate(rows, *, conditional):
    integral = F(0)
    book = []
    for row in rows:
        if not isinstance(row.error, F):
            raise ValueError("exact paper error required")
        cap = CAPS.get(row.thermal_class)
        if cap is None:
            book.append((None, None, integral, "unqualified_thermal_context"))
            continue
        requested = row.error + integral
        represented = min(cap, max(-cap, requested))
        outward = (requested - represented) * row.error > 0
        if not (conditional and outward):
            integral += row.error / 2
        book.append((requested, represented, integral, "limited" if represented != requested else "within"))
    return book


if __name__ == "__main__":
    trace = [Row(F(1), "paper_derated")]*4 + [Row(F(0), "paper_normal")]
    print("PAPER ONLY. No current/torque command.")
    print("no condition", simulate(trace, conditional=False))
    print("conditional", simulate(trace, conditional=True))
