"""Synthetic cube, closed-loop, and thermal ledgers; no PCB generation."""
from dataclasses import dataclass
from fractions import Fraction as F


@dataclass(frozen=True)
class Box:
    lo: tuple
    hi: tuple

    def valid(self):
        return len(self.lo) == len(self.hi) == 3 and all(a < b for a, b in zip(self.lo, self.hi))


def clearances(a, b):
    if not a.valid() or not b.valid():
        raise ValueError("invalid paper boxes")
    return tuple(max(lb-ha, la-hb) for la, ha, lb, hb in zip(a.lo, a.hi, b.lo, b.hi))


def thermal_rise(power_W, shared_K_W, branch1_K_W, branch2_K_W):
    if power_W < 0 or not all(x > 0 for x in (shared_K_W, branch1_K_W, branch2_K_W)):
        raise ValueError("invalid positive fictional resistances")
    parallel = 1 / (1 / branch1_K_W + 1 / branch2_K_W)
    return power_W * (shared_K_W + parallel)


def loop_closed(segments):
    return (len(segments) > 1 and all(a and b and a != b for a, b in segments)
            and all(edge[1] == nxt[0] for edge, nxt in zip(segments, segments[1:] + segments[:1])))


BOARD_ITEM = Box((0, 0, 0), (4, 4, 3))
FIXTURE = Box((2, 1, 2), (5, 5, 4))
LOOP = (("paper-source", "paper-switch"), ("paper-switch", "paper-load"),
        ("paper-load", "paper-source"))


def review(placed, excluded, segments, thermal_input, toy_drc):
    sep = clearances(placed, excluded)
    if toy_drc not in ("pass", "fail", "missing"):
        raise ValueError("unknown synthetic rule status")
    return {"separation_by_axis": sep, "overlap_or_touch": max(sep) <= 0,
            "loop_closed": loop_closed(segments), "thermal_rise_paper_K": (
                thermal_rise(*thermal_input) if thermal_input is not None else None),
            "external_toy_rule_status": toy_drc, "release": "not_evaluated"}


if __name__ == "__main__":
    therm = tuple(map(F, (2, 1, 3, 6)))
    print("PAPER ONLY", review(BOARD_ITEM, FIXTURE, LOOP, therm, "pass"))
    print("PAPER MISSING", review(BOARD_ITEM, FIXTURE, LOOP[:-1], None, "pass"))
