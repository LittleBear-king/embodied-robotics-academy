"""Finite fictional evidence inventory: qualification, coverage, and exact optima."""
from itertools import product


def need(ok, label):
    if not ok:
        raise RuntimeError(label)


def classify(positive, negative):
    if positive:
        return "conflict" if negative else "supported"
    return "contradicted" if negative else "uncovered"


def register(target, rows):
    accepted, rejected, keys = [], {}, set()
    for key, claims, cost, excluded in rows:
        if key in keys:
            raise ValueError("duplicate evidence key")
        keys.add(key)
        claims = frozenset(claims)
        if not claims <= target:
            raise ValueError("claim outside scope")
        if type(cost) is not int or cost < 0:
            raise ValueError("invalid paper cost")
        if excluded:
            rejected[key] = excluded
        else:
            accepted.append((key, claims, cost))
    return accepted, rejected


def exhaustive(target, rows):
    best, answers = None, set()
    for chosen in product((False, True), repeat=len(rows)):
        ids, cov, total = [], set(), 0
        for enabled, (k, claims, cost) in zip(chosen, rows):
            if enabled:
                ids.append(k)
                cov.update(claims)
                total += cost
        if cov != target:
            continue
        if best is None or total < best:
            best, answers = total, set()
        if total == best:
            answers.add(tuple(sorted(ids)))
    return best, answers


def dynamic(target, rows):
    bit = {k: 1 << i for i, k in enumerate(sorted(target))}
    dp = {0: (0, {()})}
    for k, claims, cost in rows:
        cmask = sum(bit[u] for u in claims)
        fresh = {}
        for seen, (score, packs) in dp.items():
            for state, value, chosen in (
                (seen, score, packs),
                (seen | cmask, score+cost, {tuple(sorted((*v, k))) for v in packs}),
            ):
                if state not in fresh or value < fresh[state][0]:
                    fresh[state] = value, set(chosen)
                elif value == fresh[state][0]:
                    fresh[state][1].update(chosen)
        dp = fresh
    return dp.get(sum(bit.values()), (None, set()))


def verify(target, rows):
    best, packs = exhaustive(target, rows)
    need((best, packs) == dynamic(target, rows), f"different coverage solutions: {rows}")
    raw = {k: (claims, price) for k, claims, price in rows}
    missing = target - set().union(*(claims for _, claims, _ in rows))
    need(bool(missing) == (best is None), "union obstruction")
    need(bool(packs) == (best is not None), "exists iff witnesses")
    for pack in packs:
        need(len(pack) == len(set(pack)), "repeated key inside package")
        need(set().union(*(raw[k][0] for k in pack)) == target, "witness misses target")
        need(sum(raw[k][1] for k in pack) == best, "witness cost mismatch")
    return best, packs, missing


def reject(fn, reason):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == reason, f"unexpected error: {exc}")
    else:
        raise RuntimeError("missing rejection: " + reason)


def main():
    universe = set("abcdef")
    inventory = [("A", "abc", 4, ""), ("B", "de", 3, ""), ("C", "f", 1, ""),
                 ("D", "abdf", 5, ""), ("E", "ce", 3, ""),
                 ("X", "abcdef", 0, "stale"), ("Y", "f", 0, "unverified")]
    rows, excluded = register(universe, inventory)
    best, packs, missing = verify(universe, rows)
    need((best, packs, missing) == (8, {("A", "B", "C"), ("D", "E")}, set()),
         "hand minimum and ties")
    need(len(rows) == 5 and excluded == {"X": "stale", "Y": "unverified"},
         "qualification")
    need(not missing and best > 7, "budget vs missing coverage")
    need(verify(universe, [r for r in rows if r[0] not in "CD"]) == (None, set(), {"f"}),
         "independent no-cover witness")
    need(verify(set(), [])[0:2] == (0, {()}) and verify({"a"}, [])[0] is None,
         "empty package vs no package")
    need(len(verify(universe, rows + [("Z", frozenset(), 0)])[1]) == 4,
         "zero-priced redundant witness retained")
    need([classify(a, b) for a, b in product((False, True), repeat=2)] ==
         ["uncovered", "contradicted", "supported", "conflict"], "distinct evidence states")
    reject(lambda: register(universe, inventory + [inventory[0]]), "duplicate evidence key")
    reject(lambda: register(universe, [("Z", "z", 0, "")]), "claim outside scope")
    reject(lambda: register(universe, [("Z", "a", -1, "")]), "invalid paper cost")
    print("requirements=6 eligible=5 excluded=X,Y minimum=8 packages=ABC,DE")
    print("budget7=insufficient missing_after_remove_C_D=f")
    target = set("abc")
    masks = [frozenset(k for i, k in enumerate("abc") if m & (1 << i)) for m in range(8)]
    shapes = cases = 0
    for cov in product(masks, repeat=3):
        shapes += 1
        for costs in ((0, 0, 0), (1, 2, 3), (0, 3, 1)):
            verify(target, list(zip("ABC", cov, costs)))
            cases += 1
    need((shapes, cases) == (512, 1536), "finite case coverage")
    print(f"inventory_shapes={shapes} exact_cost_cases={cases}")
    print("controls=eligibility,budget,uncovered,ties,empty,zero_redundancy,state,duplicate,scope,cost")
    print("offline fictional paper audit only")


if __name__ == "__main__":
    main()
