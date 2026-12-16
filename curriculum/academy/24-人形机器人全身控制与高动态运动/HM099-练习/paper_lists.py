"""Fictitious paper checklist coverage and exact equal-order allocations."""
from fractions import Fraction as Q
from itertools import permutations, product


def need(ok, where):
    if not ok:
        raise RuntimeError(where)


def ingest(rows, weights):
    out = {}
    for person, keys in rows:
        keys = tuple(keys)
        if person in out:
            raise ValueError("repeated source")
        if len(set(keys)) != len(keys):
            raise ValueError("repeated key inside one list")
        if any(k not in weights for k in keys):
            raise ValueError("key outside frozen universe")
        out[person] = frozenset(keys)
    return out


def weight(keys, weights):
    return sum((weights[k] for k in keys), Q(0))


def perm_average(lists, weights):
    sums = dict.fromkeys(lists, Q(0))
    n = 0
    for order in permutations(lists):
        seen = set()
        for person in order:
            fresh = lists[person] - seen
            sums[person] += weight(fresh, weights)
            seen.update(fresh)
        n += 1
    return {k: v/n for k, v in sums.items()}


def indexed(lists, weights):
    owners = {k: set() for k in weights}
    for p, keys in lists.items():
        for k in keys:
            owners[k].add(p)
    shares = dict.fromkeys(lists, Q(0))
    only = dict.fromkeys(lists, Q(0))
    selected = set()
    refs = 0
    for k, people in owners.items():
        if not people:
            continue
        selected.add(k)
        refs += len(people)
        for p in people:
            shares[p] += weights[k] / len(people)
            if len(people) == 1:
                only[p] += weights[k]
    return shares, only, selected, refs


def verify(lists, weights):
    shares, unique, selected, mentions = indexed(lists, weights)
    need(shares == perm_average(lists, weights), f"shares disagree: {lists} {weights}")
    combined = set().union(*lists.values())
    need(selected == combined and mentions == sum(map(len, lists.values())),
         "coverage provenance")
    need(sum(shares.values()) == weight(combined, weights), "allocation conservation")
    for p in lists:
        others = set().union(*(s for other, s in lists.items() if other != p))
        need(unique[p] == weight(combined - others, weights), "unique vs removal")
    return shares, unique, selected, mentions


def reject(fn, reason):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == reason, f"unexpected rejection {exc}")
    else:
        raise RuntimeError("did not reject: " + reason)


def main():
    weights = dict(zip("abcdef", map(Q, (1, 2, 3, 6, 4, 2))))
    lists = ingest([("A", "abdf"), ("B", "bcde"), ("C", "cdf")], weights)
    shares, unique, covered, mentions = verify(lists, weights)
    need((shares, unique) == (
        {"A": Q(5), "B": Q(17, 2), "C": Q(9, 2)},
        {"A": Q(1), "B": Q(4), "C": Q(0)}), "fixed allocation")
    raw = sum(weight(s, weights) for s in lists.values())
    need((len(covered), mentions, weight(covered, weights), raw) == (6, 11, 18, 37),
         "reference counts")
    need(raw - sum(weight(lists[a] & lists[b], weights)
                   for a, b in (("A", "B"), ("A", "C"), ("B", "C"))) +
         weight(lists["A"] & lists["B"] & lists["C"], weights) == 18, "inclusion-exclusion")
    need(weight(lists["A"], weights) != shares["A"], "single ordering not average")
    need((weights["a"]/3 != weights["a"]) and unique["A"] == weights["a"],
         "fixed group count not per-item count")
    need(verify({"C": frozenset("z")}, {"z": Q(0)})[2] == {"z"}, "zero still covers")
    need(verify({}, weights) == ({}, {}, set(), 0), "empty source group")
    swapped = {k: lists[{"A": "B", "B": "A", "C": "C"}[k]] for k in lists}
    need(verify(swapped, weights)[0] == {"A": shares["B"], "B": shares["A"], "C": shares["C"]},
         "named allocation, not positions")
    reject(lambda: ingest([("A", "aa")], weights), "repeated key inside one list")
    reject(lambda: ingest([("A", "z")], weights), "key outside frozen universe")
    reject(lambda: ingest([("A", "a"), ("A", "b")], weights), "repeated source")
    pool = [frozenset(k for j, k in enumerate("xyz") if mask & (1 << j)) for mask in range(8)]
    shapes = cases = 0
    for x, y, z in product(pool, repeat=3):
        roster = {"A": x, "B": y, "C": z}
        shapes += 1
        for ws in ((1, 1, 1), (0, 2, 5), (Q(1, 2), Q(3, 4), Q(5, 3))):
            verify(roster, dict(zip("xyz", map(Q, ws))))
            cases += 1
    need((shapes, cases) == (512, 1536), "finite domain counts")
    print("references=11 distinct=6 raw_weight=37 union_weight=18")
    print("mean_marginals=A:5,B:17/2,C:9/2 unique=A:1,B:4,C:0")
    print(f"list_shapes={shapes} exact_weighted_cases={cases}")
    print("controls=double_counting,local_denominator,order,zero,empty,identity,duplicate_key,unknown_key,duplicate_source")
    print("fictional offline paper coverage only")


if __name__ == "__main__":
    main()
