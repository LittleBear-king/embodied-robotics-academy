"""Exact interval exercise only: no hardware, frame, network, or clock access."""
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
from typing import Optional


def interval(pair):
    if len(pair) != 2 or any(type(x) not in (int, Q) or x < 0 for x in pair) or pair[0] > pair[1]:
        raise ValueError("invalid bounded classroom interval")
    return tuple(map(Q, pair))


@dataclass(frozen=True)
class Path:
    name: str
    arrival: tuple
    next_arrival: tuple
    settle: int
    guard: int


@dataclass(frozen=True)
class Grid:
    quanta: int = 10
    quantum_ns: int = 20
    lead_min: int = 5
    tail_min: int = 2
    uncertainty: tuple = (10, 10)
    margin: int = 8


@dataclass(frozen=True)
class Loop:
    current: tuple = (215, 235)
    next_edge: tuple = (215, 235)
    settle: int = 12
    guard: int = 15
    compare_limit: int = 300


def window(t, path):
    if type(t) not in (int, Q) or t <= 0 or min(path.settle, path.guard) < 0:
        raise ValueError("invalid window parameters")
    if not path.arrival or not path.next_arrival:
        raise ValueError("empty path")
    now = tuple(map(interval, path.arrival))
    nxt = tuple(map(interval, path.next_arrival))
    return sum(x[1] for x in now) + path.settle, t + sum(x[0] for x in nxt) - path.guard


def fit(stable, sample):
    lo, hi = stable
    a, b = sample
    return min(a - lo, hi - b)


def choose(grid, paths):
    vals = (grid.quanta, grid.quantum_ns, grid.lead_min, grid.tail_min, grid.margin)
    if any(type(x) is not int or x <= 0 for x in vals):
        raise ValueError("invalid classroom grid")
    # Uncertainty is directional magnitudes rather than the endpoints of one interval.
    if len(grid.uncertainty) != 2 or any(
        type(x) not in (int, Q) or x < 0 for x in grid.uncertainty
    ):
        raise ValueError("invalid sample uncertainty")
    if not paths or any(path is None for path in paths):
        return None, (), "input_unknown"
    if len({p.name for p in paths}) != len(paths):
        raise ValueError("ambiguous observation point")
    t = grid.quanta * grid.quantum_ns
    stable = tuple(window(t, p) for p in paths)
    before, after = grid.uncertainty
    table = []
    for k in range(grid.lead_min, grid.quanta):
        center = grid.quantum_ns * k
        sample = (center - before, center + after)
        left_tail_ok = grid.quanta - k >= grid.tail_min
        margins = tuple(fit(w, sample) for w in stable)
        good = left_tail_ok and all(x >= grid.margin for x in margins)
        table.append((k, center, sample, margins, left_tail_ok, good))
    eligible = [row for row in table if row[-1]]
    if not eligible:
        return None, tuple(table), "no_grid_point_proved"
    best = max(eligible, key=lambda row: (min(row[3]), -row[0]))
    return best[0], tuple(table), "receiver_window_proved"


def local(t, loop, comparison: Optional[tuple], association_known):
    if comparison is None or association_known is not True or loop is None:
        return "local_unproved", None
    if t <= 0 or min(loop.settle, loop.guard, loop.compare_limit) < 0:
        raise ValueError("bad local contract")
    _, late = interval(loop.current)
    early_next, _ = interval(loop.next_edge)
    span = (late + loop.settle, t + early_next - loop.guard)
    sample = interval(comparison)
    if sample[1] > loop.compare_limit:
        return "outside_comparator_contract", span
    return ("local_window_proved" if fit(span, sample) >= 0
            else "local_window_unproved"), span


def sample_drift(elapsed_ns, relative_phase_bound_ppm):
    if any(type(x) not in (int, Q) or x < 0 for x in (elapsed_ns, relative_phase_bound_ppm)):
        raise ValueError("invalid phase-error input")
    return Q(elapsed_ns) * Q(relative_phase_bound_ppm) / 10**6


def check():
    far = Path("far", ((15, 35), (30, 55), (15, 30)),
               ((10, 35), (26, 55), (10, 30)), 15, 35)
    near = Path("near", ((8, 25), (13, 28), (5, 15)),
                ((5, 25), (14, 28), (4, 15)), 10, 25)
    grid, loop = Grid(), Loop()
    winner, table, status = choose(grid, (far, near))
    cases = [
        (window(200, far), (135, 211)),
        (window(200, near), (78, 198)),
        (fit((135, 211), (150, 170)), 15),
        (fit((78, 198), (150, 170)), 28),
        (fit((135, 211), (135, 150)), 0),
        (fit((135, 211), (130, 150)), -5),
        ((winner, status), (8, "receiver_window_proved")),
        (table[2], (7, 140, (130, 150), (-5, 48), True, False)),
        (table[3], (8, 160, (150, 170), (15, 28), True, True)),
        (table[4], (9, 180, (170, 190), (21, 8), False, False)),
        (choose(replace(grid, quanta=8), (far, near))[2], "no_grid_point_proved"),
        (choose(replace(grid, quanta=12), (far, near))[0], 9),
        (choose(grid, (far, replace(near, guard=46)))[2], "no_grid_point_proved"),
        (choose(replace(grid, margin=15), (far, near))[0], 8),
        (choose(replace(grid, margin=16), (far, near))[0], None),
        (choose(grid, (far, None))[2], "input_unknown"),
        (choose(grid, ())[2], "input_unknown"),
        (choose(grid, (near, far))[0], 8),
        (choose(grid, (replace(far, settle=200), near))[0], None),
        (local(200, loop, (150, 170), True), ("local_window_unproved", (247, 400))),
        (local(200, loop, (260, 280), True), ("local_window_proved", (247, 400))),
        (local(200, loop, (247, 300), True)[0], "local_window_proved"),
        (local(200, loop, (246, 300), True)[0], "local_window_unproved"),
        (local(200, loop, (260, 301), True)[0], "outside_comparator_contract"),
        (local(200, loop, (260, 280), False)[0], "local_unproved"),
        (local(200, loop, None, True)[0], "local_unproved"),
        (local(160, loop, (260, 280), True)[0], "local_window_proved"),
        (sample_drift(1000, 125), Q(1, 8)),
    ]
    for n, (got, want) in enumerate(cases, 1):
        assert got == want, (n, got, want)
    malformed = (
        lambda: interval((3, 2)), lambda: window(0, far),
        lambda: choose(replace(grid, uncertainty=(-1, 0)), (far, near)),
        lambda: choose(grid, (far, far)), lambda: sample_drift(10, -1),
    )
    for case in malformed:
        try:
            case()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid classroom input accepted")
    corners = 0
    for span in ((0, 20), (8, 12), (10, 10)):
        for a, b in product(range(22), repeat=2):
            if a > b:
                continue
            endpoints_ok = all(span[0] <= x <= span[1] for x in range(a, b + 1))
            assert endpoints_ok == (fit(span, (a, b)) >= 0)
            corners += 1
    print(f"PASS: {len(cases)+len(malformed)} fixed checks and {corners} interval examples")
    print("grid: k center sample margins nominal-tail-ok accepted")
    for row in table:
        k, center, sample, margins, spare, accept = row
        print(k, center, sample, tuple(str(x) for x in margins), spare, accept)
    print("receiver candidate:", winner, status)
    print("local comparison:", local(200, loop, (260, 280), True))


if __name__ == "__main__":
    check()
