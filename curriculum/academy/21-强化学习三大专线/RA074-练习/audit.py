"""Pure offline rational interquartile score audit."""
from fractions import Fraction as F
import json


def probability_atoms(atoms):
    atoms = [(F(x), F(p)) for x, p in atoms]
    if not atoms or any(p <= 0 for _, p in atoms) or sum(p for _, p in atoms) != 1:
        raise ValueError("require positive masses summing to one")
    return atoms


def uniform(values):
    if not values:
        raise ValueError("unknown empty population")
    return [(x, F(1, len(values))) for x in values]


def iqm(atoms):
    start = total = F(0)
    for x, p in sorted(probability_atoms(atoms)):
        end = start + p
        kept = max(F(0), min(end, F(3, 4)) - max(start, F(1, 4)))
        total += kept * x
        start = end
    return 2 * total


def floor_trim(values):
    if not values:
        raise ValueError("undefined for empty scores")
    ordered = sorted(F(x) for x in values)
    k = len(ordered) // 4
    core = ordered[k:len(ordered) - k]
    return sum(core) / len(core)


def equal_tasks(tasks):
    if not tasks or any(not task for task in tasks):
        raise ValueError("frozen task mass cannot be silently removed")
    return [(x, F(1, len(tasks)*len(task))) for task in tasks for x in task]


def survival(atoms, tau):
    return sum((p for x, p in probability_atoms(atoms) if x >= tau), F(0))


def available_bounds(slots):
    if not slots or any(lo > hi for lo, hi in slots):
        raise ValueError("need nonempty ordered interval bounds")
    return tuple(iqm(uniform(values)) for values in zip(*slots))


def report():
    five = [0, 1, 3, 9, 10]
    reference = [F(17, 4)] * 5
    a, b = [0, 4, 7, 9], [5, 6, 10, -20]
    tail_a, tail_b = [0, 2, 2, 2, 2, 4, 4, 4], [-30, -10, 3, 3, 3, 3, 6, 6]
    low, high = [0, 2], [8]*6
    text = lambda xs: list(map(str, xs))
    q = lambda values: iqm(uniform(values))
    return {
        "five_fraction_floor_reference": text([q(five), floor_trim(five), q(reference)]),
        "marginals_and_paired_delta": text([q(a), q(b), q([y-x for x,y in zip(a,b)])]),
        "task_equal_and_row_equal": text([iqm(equal_tasks([low,high])), q(low+high)]),
        "tail_iqm": text([q(tail_a), q(tail_b)]),
        "tail_pass_at_zero": text([survival(uniform(tail_a),0),survival(uniform(tail_b),0)]),
        "completion_bounds": text(available_bounds([(-40,6)]+[(x,x) for x in tail_b[1:]])),
        "scope": "synthetic/rational; no training, simulator, hardware, or network",
    }


if __name__ == "__main__":
    print(json.dumps(report(), ensure_ascii=False, sort_keys=True))
