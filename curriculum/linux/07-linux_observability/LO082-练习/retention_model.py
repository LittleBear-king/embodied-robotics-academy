import argparse
from collections import deque
from itertools import product


def check(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def retain(states, capacity, max_age, query):
    admitted = deque()
    selected_out = refused = evicted = 0
    for i, state in enumerate(states, 1):
        if state == 0:
            selected_out += 1
        elif state == 1:
            refused += 1
        else:
            admitted.append(i)
            if len(admitted) > capacity:
                admitted.popleft()
                evicted += 1
    visible = tuple(i for i in admitted if query - i <= max_age)
    return (selected_out, refused, evicted, len(admitted) - len(visible), visible)


def independent(states, capacity, max_age, query):
    ids = set(range(1, len(states)+1))
    rejected = {i for i in ids if states[i-1] == 0}
    blocked = {i for i in ids if states[i-1] == 1}
    accepted = ids - rejected - blocked
    protected = set(sorted(accepted, reverse=True)[:capacity])
    assertable = protected & set(range(query-max_age, query+1))
    return (len(rejected), len(blocked), len(accepted-protected),
            len(protected-assertable), tuple(sorted(assertable)))


def deadlines(ids, values):
    visible = set(ids)
    results = []
    for i in range(1, 11, 2):
        results.append("unknown" if not {i, i+1} <= visible else
                       "timely" if values[i] + 5 >= values[i+1] else "late")
    return tuple(results.count(k) for k in ("timely", "late", "unknown"))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    states = (2, 2, 2, 1, 2, 0, 0, 2, 2, 2)
    values = (None, 0, 3, 1, 8, 2, 6, 4, 13, 5, 10)
    base = retain(states, 5, 5, 11)
    check(base == (2, 1, 2, 2, (8, 9, 10)), "base retention mismatch")
    check(base == independent(states, 5, 5, 11), "reference retention mismatch")
    evidence = deadlines(base[-1], values)
    check(evidence == (1, 0, 4), "evidence mismatch")
    modified = list(values)
    modified[4], modified[7] = 3, 9
    check(tuple(values[i] for i in base[-1]) == tuple(modified[i] for i in base[-1]),
          "counterfactual visible projection mismatch")
    all_ids = range(1, 11)
    check(deadlines(all_ids, values) == (3, 2, 0) and deadlines(all_ids, modified) == (5, 0, 0),
          "counterfactual reality mismatch")
    extended = retain(states, 5, 6, 11)
    check(extended[-1] == (5, 8, 9, 10) and deadlines(extended[-1], values) == evidence,
          "extended retention mismatch")
    check(retain(states, 10, 5, 11)[-1] == base[-1], "capacity-only result mismatch")
    grid = 0
    for v in product(range(3), repeat=4):
        for cap, age in product(range(5), repeat=2):
            res = retain(v, cap, age, 4)
            check(independent(v, cap, age, 4) == res, "grid reference mismatch")
            check(sum(res[:4]) + len(res[-1]) == len(v), "grid conservation mismatch")
            grid += 1
    check(grid == 2025, "grid count mismatch")
    print(f"contract=LO082-v1 source=10 filtered=2 refused=1 capacity_out=2 expired=2 visible=3 "
          f"planned=5 timely=1 late=0 unknown=4 grid={grid} paired_worlds=2")


if __name__ == "__main__":
    main()

