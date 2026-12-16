"""Finite display-card contract proofs; no external data or equipment."""
from itertools import combinations

RULES = "ABCDE"
U = frozenset(range(8))
REJECTED = (
    (0, 1, 2, 3),
    (4, 5),
    (2, 3, 6, 7),
    (0, 2, 4, 6),
    (1, 3, 5, 7),
)


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def powers(s):
    for n in range(len(s)+1):
        for subset in combinations(s, n):
            yield frozenset(subset)


def flags(i):
    x, y, z = i // 4 == 1, (i % 4) // 2 == 1, i % 2 == 1
    return dict(zip(RULES, (x, not x or y, not y, z, not z)))


def row_find(s, universe=U):
    return frozenset(i for i in universe if all(flags(i)[rule] for rule in s))


def mask_find(s):
    rejected = 0
    for rule, cells in zip(RULES, REJECTED):
        if rule in s:
            rejected |= sum(1 << i for i in cells)
    accepted = ((1 << 8) - 1) & ~rejected
    return frozenset(i for i in U if accepted & (1 << i))


def greedy(order, results):
    active = frozenset(order)
    require(not results[active], "greedy requires empty full contract")
    for r in order:
        trial = active - {r}
        if not results[trial]:
            active = trial
    return active


def name(s):
    return "".join(sorted(s))


def main():
    checks = {}
    for s in powers(RULES):
        a, b = row_find(s), mask_find(s)
        require(a == b, f"disagreement: {name(s)} {sorted(a ^ b)}")
        checks[s] = b
    require(len(checks) == 32 and sum(map(bool, checks.values())) == 21,
            "coverage counts")
    bad = {s for s in checks if not checks[s]}
    cores = {s for s in bad if all(checks[s - {r}] for r in s)}
    abc, de = frozenset("ABC"), frozenset("DE")
    require(cores == {abc, de}, "core set")
    # Structural proof as a third check on individual subsets.
    require(all((s in bad) == (abc <= s or de <= s) for s in checks),
            "factorized conflict theorem")
    hand = {"A": 0, "B": 4, "C": 6, "D": 0, "E": 1}
    for core in cores:
        for removed in core:
            require(hand[removed] in checks[core - {removed}],
                    f"invalid deletion witness {removed} in {name(core)}")
    full = frozenset(RULES)
    restored = {drop for drop in checks if checks[full - drop]}
    hits = {drop for drop in checks if all(drop & core for core in cores)}
    require(restored == hits, "repair hitting-set characterization")
    minima = {d for d in restored if all(d - {r} not in restored for r in d)}
    expected = {"AD": 0, "AE": 1, "BD": 4, "BE": 5, "CD": 6, "CE": 7}
    require({name(d) for d in minima} == set(expected), "minimal deletions")
    for drop in minima:
        require(checks[full-drop] == {expected[name(drop)]}, "repair witness")
    require(greedy("ABCDE", checks) == de and greedy("DEABC", checks) == abc,
            "different valid greedy outputs")
    require(min(map(len, cores)) == 2 and len(abc) == 3, "minimum vs inclusion")
    require(not checks[full - {"A"}], "single deletion not a repair")
    require(2 in checks[frozenset("B")], "implication not equivalence")
    require(checks[frozenset("AB")] == {6, 7} and
            not (set(REJECTED[0]) & set(REJECTED[1])), "reject union not intersection")
    require(not row_find("BC", frozenset(range(4, 8))) and checks[frozenset("BC")],
            "scope-change counterexample")
    require(len(checks[frozenset("D")]) == len(checks[frozenset("E")]) and
            not (checks[frozenset("D")] & checks[frozenset("E")]), "equal size trap")
    print("subsets=32 feasible=21 infeasible=11")
    print("inclusion_minimal_conflicts=ABC,DE shortest=DE")
    print("minimal_deletions=AD:000,AE:001,BD:100,BE:101,CD:110,CE:111")
    print("negative_controls=greedy_order,minimum_vs_minimal,partial_repair,implication,reject_union,scope,equal_cardinality")
    print("offline fictional display-card logic only")


if __name__ == "__main__":
    main()
