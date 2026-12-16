"""Relational composition for arbitrary invented school catalogue labels."""
from itertools import product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check(a, b, c, left, right):
    require(bool(a) and bool(b) and bool(c), "empty-domain")
    require(left <= set(product(a, b)) and right <= set(product(b, c)), "unknown-key")


def witness_join(a, b, c, left, right):
    check(a, b, c, left, right)
    out = {}
    for first, bridge in sorted(left):
        for key, end in sorted(right):
            if bridge == key:
                out.setdefault((first, end), set()).add(bridge)
    return out


def bool_matrix(a, b, c, left, right):
    check(a, b, c, left, right)
    rows = [[(i, k) in left for k in b] for i in a]
    cols = [[(k, j) in right for k in b] for j in c]
    return {(i, j) for i, r in zip(a, rows) for j, s in zip(c, cols)
            if any(x and y for x, y in zip(r, s))}


def domain_subsets(x, y):
    pairs = list(product(x, y))
    return [{p for i, p in enumerate(pairs) if flag & (1 << i)}
            for flag in range(1 << len(pairs))]


def test():
    n = 0
    for a in (("a1",), ("a1", "a2")):
        for b in (("b1",), ("b1", "b2")):
            for c in (("c1",), ("c1", "c2")):
                for l, r in product(domain_subsets(a, b), domain_subsets(b, c)):
                    result = witness_join(a, b, c, l, r)
                    require(set(result) == bool_matrix(a, b, c, l, r), "composition")
                    require(all(bool(keys) and all((i,k) in l and (k,j) in r for k in keys)
                                for (i,j), keys in result.items()), "witness")
                    n += 1
    a, b, c = ("a",), ("p", "q"), ("z",)
    require(not witness_join(a, b, c, {("a", "p")}, {("q", "z")}), "incompatible-key")
    require(witness_join(a, b, c, {("a", "p"), ("a", "q")}, {("p", "z"), ("q", "z")})
            == {("a", "z"): {"p", "q"}}, "multiple-keys")
    for args, reason in [(((), b, c, set(), set()), "empty-domain"),
                         ((a, b, c, {("a", "z")}, set()), "unknown-key"),
                         ((a, b, c, set(), {("a", "z")}), "unknown-key")]:
        try:
            witness_join(*args)
        except ValueError as exc:
            require(str(exc) == reason, "wrong-error")
        else:
            raise RuntimeError("inadmissible school relation")
    print(f"fictional relation pairs: {n}; witness contrasts: 2; negative inputs: 3")


if __name__ == "__main__":
    test()
