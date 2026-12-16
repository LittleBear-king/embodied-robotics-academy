"""Finite paper-story exercise, no external inputs or actions."""
from itertools import product

P, F, U = "pass", "counterexample", "unknown"
POINTS = (
    ("ordinary", 1, frozenset("N")),
    ("amendment", 2, frozenset("A")),
    ("edition", 1, frozenset("V")),
    ("joint", 2, frozenset("NA")),
    ("story-retell", 1, frozenset()),
)
GOALS = "VNA"


def equal(actual, expected, label):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def decision(vector):
    if F in vector:
        return "revise-paper"
    if U in vector:
        return "seek-paper-evidence"
    return "bounded-paper-review"


def decision_reference(vector):
    rank = min({F: 0, U: 1, P: 2}[item] for item in vector)
    return ("revise-paper", "seek-paper-evidence", "bounded-paper-review")[rank]


def allowed(unknown, bound):
    return tuple((name, points, covered) for name, points, covered in POINTS
                 if name != "joint" or (bound and "V" not in unknown))


def brute_cost(unknown, actions):
    feasible = []
    for selection in product((False, True), repeat=len(actions)):
        chosen = [action for action, take in zip(actions, selection) if take]
        cover = set().union(*(action[2] for action in chosen))
        if unknown <= cover:
            feasible.append(sum(action[1] for action in chosen))
    return min(feasible, default=None)


def table_cost(unknown, actions):
    states = {frozenset(): 0}
    for _, points, cover in actions:
        for prev, cost in tuple(states.items()):
            reached = prev | cover
            states[reached] = min(states.get(reached, float("inf")), points + cost)
    return min((cost for covered, cost in states.items() if covered >= unknown), default=None)


def within(unknown, bound, budget):
    cost = brute_cost(unknown, allowed(unknown, bound))
    return cost if cost is not None and cost <= budget else None


for vector in product((P, F, U), repeat=4):
    equal(decision(vector), decision_reference(vector), f"state {vector}")

count = 0
for subset in product((False, True), repeat=3):
    unknown = frozenset(g for g, include in zip(GOALS, subset) if include)
    for bound in (False, True):
        actions = allowed(unknown, bound)
        equal(brute_cost(unknown, actions), table_cost(unknown, actions), f"{unknown} {bound}")
        count += 1
equal(within(frozenset("NA"), True, 2), 2, "same-edition joint")
equal(within(frozenset("VNA"), False, 4), 4, "three separate reviews")
equal(within(frozenset("VNA"), False, 3), None, "budget gap")
equal(within(frozenset(), False, 0), 0, "no evidence gap")
equal(decision((P, P, F, U)), "revise-paper", "counterexample survives unknown")
print(f"decisions compared: 81; coverage plans compared: {count}")
print("joint prerequisites, insufficient budget, empty gaps and counterexample checked")
