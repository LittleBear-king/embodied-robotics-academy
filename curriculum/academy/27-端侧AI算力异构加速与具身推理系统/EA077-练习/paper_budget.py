from itertools import product

MODES = ("B", "S", "F")
BASE = (1, 2, 3)
FIXTURE = ((4, 5, 4), (3, 3, 7), (2, 2, 6),
           (3, 5, 8), (4, 1, 1), (2, 2, 10))


def check(rows):
    for row in rows:
        if len(row) != 3 or any(type(x) is not int or x < 0 for x in row):
            raise ValueError("bad paper budget or score")


def cost(previous, mode):
    return BASE[mode] + int(mode == 2 and previous != 2)


def keep_best(states, mode, value, sequence):
    if mode not in states or value > states[mode][0]:
        states[mode] = value, {sequence}
    elif value == states[mode][0]:
        states[mode][1].add(sequence)


def forward(rows):
    check(rows)
    states = {0: (0, {""})}
    for budget, summary, full in rows:
        points = (0, summary, full)
        nxt = {}
        for prev, (score, paths) in states.items():
            for mode, label in enumerate(MODES):
                if cost(prev, mode) <= budget:
                    for path in paths:
                        keep_best(nxt, mode, score + points[mode], path + label)
        states = nxt
    if not states:
        return None, ()
    maximum = max(value for value, _ in states.values())
    return maximum, tuple(sorted(path for total, paths in states.values()
                                 if total == maximum for path in paths))


def exhaustive(rows):
    # Independent contract: classify the printed strings, not DP prefixes.
    all_scores = {}
    for plan in product("BSF", repeat=len(rows)):
        total = 0
        feasible = True
        for (budget, s, f), prev, label in zip(rows, ("B",) + plan, plan):
            fee, score = (1, 0) if label == "B" else (2, s) if label == "S" else (
                (3, f) if prev == "F" else (4, f))
            if fee > budget:
                feasible = False
                break
            total += score
        if feasible:
            all_scores["".join(plan)] = total
    if not all_scores:
        return None, ()
    top = max(all_scores.values())
    return top, tuple(sorted(name for name, score in all_scores.items() if score == top))


def immediate(rows):
    check(rows)
    prev, score, out = 0, 0, ""
    for budget, s, f in rows:
        points = (0, s, f)
        candidates = [mode for mode in range(3) if cost(prev, mode) <= budget]
        if not candidates:
            return None, ""
        mode = max(candidates, key=lambda m: (points[m], -cost(prev, m), -m))
        score += points[mode]
        out += MODES[mode]
        prev = mode
    return score, out


def demand(rows, sequence):
    return tuple(cost(MODES.index(p), MODES.index(m))
                 for _, p, m in zip(rows, "B" + sequence, sequence))


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


top, plans = forward(FIXTURE)
require((top, plans), (21, ("FFSSFS", "FFSSSS")), "hand optimum")
require((top, plans), exhaustive(FIXTURE), "independent fixture")
now, current = immediate(FIXTURE)
require((now, current), (18, "SSSSSS"), "hand immediate")
require(forward(()), (0, ("",)), "empty horizon")
require(forward(((1, 0, 0), (0, 99, 99))), (None, ()), "no minimum")
require(forward(((3, 0, 9),)), (0, ("B", "S")), "no cold full")
require(forward(tuple((4, s, f) for _, s, f in FIXTURE))[0], 37, "wide budget")

cases = 0
for budgets in product(range(5), repeat=3):
    for values in product(((0, 0), (2, 1), (1, 3)), repeat=3):
        table = tuple((b, s, f) for b, (s, f) in zip(budgets, values))
        actual = forward(table)
        require(actual, exhaustive(table), "all optima")
        wider = forward(tuple((b + 1, s, f) for b, s, f in table))[0]
        require(actual[0] is None or (wider is not None and wider >= actual[0]),
                True, "budget containment")
        cases += 1

bad = [((-1, 1, 2),), ((1, -1, 0),), ((1, 2),), ((True, 0, 0),)]
for rows in bad:
    try:
        forward(rows)
    except ValueError:
        continue
    raise RuntimeError("invalid paper row accepted")

print(f"immediate score={now} plan={current}")
for seq in plans:
    print(f"optimum score={top} plan={seq} demand=" +
          ",".join(map(str, demand(FIXTURE, seq))))
print("wide score=37")
print(f"matrix={cases} invalid={len(bad)}")
