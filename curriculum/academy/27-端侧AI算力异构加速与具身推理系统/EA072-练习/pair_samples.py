from itertools import combinations, product


def candidates(left, right):
    for side in left, right:
        seen = set()
        for ident, book, kind, lo, hi in side:
            if (not ident or not book or kind not in ("letter", "color")
                    or lo < 0 or hi < lo or ident in seen):
                raise ValueError("bad sample")
            seen.add(ident)
    return {(a, b) for a, abook, akind, al, ah in left
            for b, bbook, bkind, bl, bh in right
            if abook == bbook and akind == bkind and max(al, bl) <= min(ah, bh)}


def by_left(edges, left_ids):
    order = sorted(left_ids)
    adjacency = {a: sorted(b for x, b in edges if x == a) for a in order}

    def walk(i, used, chosen):
        if i == len(order):
            return [frozenset(chosen)]
        a = order[i]
        best = walk(i + 1, used, chosen)
        for b in adjacency[a]:
            if b not in used:
                trial = walk(i + 1, used | {b}, chosen + [(a, b)])
                if len(trial[0]) > len(best[0]):
                    best = trial
                elif len(trial[0]) == len(best[0]):
                    best.extend(trial)
        return best

    return set(walk(0, set(), []))


def by_edge_subsets(edges, cap):
    edges = sorted(edges)
    for k in range(cap, -1, -1):
        legal = {frozenset(rows) for rows in combinations(edges, k)
                 if len({a for a, _ in rows}) == len({b for _, b in rows}) == k}
        if legal:
            return legal
    raise RuntimeError("empty solution lost")


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


left = [
    ("A", "one", "letter", 3, 4), ("B", "one", "letter", 3, 3),
    ("C", "one", "color", 5, 6), ("D", "one", "color", 5, 6),
    ("E", "two", "letter", 7, 7), ("F", "two", "letter", 7, 7),
    ("G", "three", "color", 3, 3),
]
right = [
    ("X", "one", "letter", 3, 3), ("Y", "one", "letter", 4, 4),
    ("U", "one", "color", 5, 5), ("V", "one", "color", 6, 6),
    ("W", "two", "letter", 7, 7), ("Z", "four", "color", 3, 3),
]
ids = [row[0] for row in left]
edges = candidates(left, right)
require(len(edges), 9, "candidate count")
best = by_left(edges, ids)
fixed = {("A", "Y"), ("B", "X")}
swap = [{("C", "U"), ("D", "V")}, {("C", "V"), ("D", "U")}]
wanted = {frozenset(fixed | s | {(e, "W")}) for s in swap for e in "EF"}
require(best, wanted, "hand solutions")
require(best, by_edge_subsets(edges, min(len(left), len(right))), "hand oracle")
require(edges, candidates(left[::-1], right[::-1]), "input order")
must = set.intersection(*(set(rows) for rows in best))
can = set.union(*(set(rows) for rows in best))
blocked = edges - can
require(must, fixed, "must")
require(blocked, {("A", "X")}, "blocked")
require(by_left(set(), []), {frozenset()}, "empty")
require(candidates([("p", "one", "letter", 0, 2)],
                   [("q", "one", "letter", 2, 4)]), {("p", "q")}, "touch")
require(candidates([("p", "one", "letter", 0, 2)],
                   [("q", "one", "letter", 3, 4)]), set(), "gap")

possible = list(product("abc", "xyz"))
matrix = 0
for choose in product((False, True), repeat=len(possible)):
    graph = {edge for edge, use in zip(possible, choose) if use}
    actual = by_left(graph, "abc")
    require(actual, by_edge_subsets(graph, 3), "graph oracle")
    matrix += 1

for bad in (left + left[:1], [("Q", "one", "letter", 3, 2)],
            [("Q", "one", "other", 1, 1)], [("Q", "one", "letter", -1, 1)]):
    try:
        candidates(bad, right)
    except ValueError:
        continue
    raise RuntimeError("bad sample not rejected")


def label(rows):
    return " ".join(a + "-" + b for a, b in sorted(rows))


print(f"edges={len(edges)} size={len(next(iter(best)))} optima={len(best)}")
print("must", label(must))
print("optional", label(can - must))
print("blocked", label(blocked))
print("left_always", "".join(sorted(set.intersection(*({a for a, _ in m} for m in best)))))
print("right_always", "".join(sorted(set.intersection(*({b for _, b in m} for m in best)))))
print(f"matrix={matrix} invalid=4")
