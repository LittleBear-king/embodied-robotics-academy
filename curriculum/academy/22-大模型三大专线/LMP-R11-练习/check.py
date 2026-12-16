from itertools import combinations

U = set(range(8))
A, B = set(range(4)), set(range(4, 8))
G = {0, 1, 2, 4, 5}
pairs = [{i, i + 4} for i in range(4)]
rows = [G, A, B, *pairs]

def minimum(rows, universe):
    for k in range(len(rows) + 1):
        if any(set().union(*c) == universe for c in combinations(rows, k)):
            return k
    return "-"

def greedy(rows, universe):
    remaining = set(universe)
    count = 0
    while remaining:
        best = max(rows, key=lambda row: len(row & remaining)) & remaining
        if not best:
            return "-"
        remaining -= best
        count += 1
    return count

def show(key, value):
    print(f"{key}={value}")

show("minimum", minimum(rows, U))
show("greedy", greedy(rows, U))
show("irredundant", minimum(pairs, U))
show("subset_deletion_loses", "yes" if all(set().union(*p) != U for p in combinations(pairs, 3)) else "no")
show("full_minus_pair_still", minimum(rows[:-1], U))
show("duplicate_no_improvement", minimum(rows + [G], U))
show("zero_column", minimum(rows, U | {8}))
