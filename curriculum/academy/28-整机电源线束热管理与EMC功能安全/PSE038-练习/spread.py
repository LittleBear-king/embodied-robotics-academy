"""Exact spread decompositions for synthetic classroom label groups."""
from fractions import Fraction as F
from itertools import product


def require(ok, message):
    if not ok:
        raise ValueError(message)


def mean(values):
    return F(sum(values), len(values))


def checked(groups):
    require(groups and all(groups), "empty-group")
    rows = [x for g in groups for x in g]
    require(len(rows) >= 2, "one-row")
    return rows


def centered(groups):
    rows = checked(groups)
    m = mean(rows)
    whole = sum((x-m)**2 for x in rows)
    inside = sum((x-mean(g))**2 for g in groups for x in g)
    across = sum(len(g)*(mean(g)-m)**2 for g in groups)
    return whole, inside, across


def paired(groups):
    rows = checked(groups)

    def disagreement(data):
        return F(sum((x-y)**2 for i, x in enumerate(data) for y in data[:i]), len(data))

    whole = disagreement(rows)
    inside = sum(disagreement(g) for g in groups)
    return whole, inside, whole - inside


def test():
    count = 0
    for n, k in ((2, 1), (3, 1), (4, 2), (5, 1), (5, 2)):
        for values in product(range(-2, 3), repeat=n):
            g = [values[:k], values[k:]]
            a = centered(g)
            require(a == paired(g) and a[0] == a[1] + a[2], "decomposition")
            require(all(x >= 0 for x in a), "negative-spread")
            count += 1
    require(centered([(0, 0), (4, 4)]) == (16, 0, 16), "context-only")
    require(centered([(0, 4), (0, 4)]) == (16, 16, 0), "within-only")
    require(centered([(0,), (2, 4, 6)]) == (20, 8, 12), "uneven-size")
    for groups, reason in (([], "empty-group"), ([(), (0, 1)], "empty-group"),
                           ([(0,)], "one-row")):
        for f in (centered, paired):
            try:
                f(groups)
            except ValueError as exc:
                require(str(exc) == reason, "wrong-error")
            else:
                raise RuntimeError("inadmissible fixture")
    print(f"fictional groups: {count}; worked contrasts: 3; negative controls: 3")


if __name__ == "__main__":
    test()
