"""Audit prerecorded fictional counter cards. No engine or control policy."""
from itertools import accumulate

STEPS = (0, 1, 2, 3)
CASE = "paper-card-v1"
PACKS = {
    "baseline": (CASE, STEPS, (4, 2, 1, 0), (-2, -1, -1)),
    "transient_then_terminal": (CASE, STEPS, (4, 2, 6, 0), (-2, 4, -6)),
    "bounded_not_finished": (CASE, STEPS, (4, 3, 2, 1), (-1, -1, -1)),
    "record_inconsistent": (CASE, STEPS, (4, 2, 1, 0), (-2, -2, 0)),
    "wrong_identity": ("paper-card-v0", STEPS, (4, 2, 1, 0), (-2, -1, -1)),
    "gap": (CASE, (0, 1, 3), (4, 2, 0), (-2, -2)),
    "same_terminal_different_prefix": (CASE, STEPS, (4, 3, 1, 0), (-1, -2, -1)),
}
EXPECTED = {
    "baseline": ("accepted_paper_trace", (), ()),
    "transient_then_terminal": ("prefix_violation", (), (2,)),
    "bounded_not_finished": ("terminal_mismatch", (), ()),
    "record_inconsistent": ("increment_mismatch", (2,), ()),
    "wrong_identity": ("wrong_identity", (), ()),
    "gap": ("invalid_shape", (), ()),
    "same_terminal_different_prefix": ("accepted_paper_trace", (), ()),
}


def need(condition, msg):
    if not condition:
        raise RuntimeError(msg)


def structure(case, steps, states, changes):
    if case != CASE:
        return "wrong_identity"
    if steps != STEPS or len(states) != 4 or len(changes) != 3 or states[0] != 4:
        return "invalid_shape"
    return None


def verdict(mismatch, outside, last):
    if mismatch:
        return "increment_mismatch"
    if outside:
        return "prefix_violation"
    return "accepted_paper_trace" if last == 0 else "terminal_mismatch"


def accumulated(case, steps, states, changes):
    bad = structure(case, steps, states, changes)
    if bad:
        return bad, (), ()
    predicted = tuple(accumulate(changes, initial=4))
    mismatch = tuple(i for i, (a, b) in enumerate(zip(predicted, states, strict=True)) if a != b)
    outside = tuple(i for i, value in enumerate(states) if not 0 <= value <= 4)
    return verdict(mismatch, outside, states[-1]), mismatch, outside


def differences(case, steps, states, changes):
    bad = structure(case, steps, states, changes)
    if bad:
        return bad, (), ()
    delta = 0
    mismatch, outside = [], []
    for t in steps[1:]:
        delta += changes[t-1] - (states[t]-states[t-1])
        if delta != 0:
            mismatch.append(t)
        if states[t] < 0 or states[t] > 4:
            outside.append(t)
    mismatch, outside = tuple(mismatch), tuple(outside)
    return verdict(mismatch, outside, states[-1]), mismatch, outside


def main():
    for name, args in PACKS.items():
        left, right = accumulated(*args), differences(*args)
        need(left == right == EXPECTED[name], name)
        print(name, "verdict="+left[0], "mismatch="+str(left[1]), "outside="+str(left[2]))
    print("checks=identity,complete_steps,telescoping,prefix_vs_terminal,nonunique_trace")


if __name__ == "__main__":
    main()
