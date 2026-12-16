from fractions import Fraction as F
from itertools import combinations, product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(values, labels):
    require(len(values) == len(labels) > 0, "same nonempty frame")
    require(all(type(y) is int for y in values), "integer scores")
    require(all(type(z) is int and z >= 0 for z in labels), "labels")


def moments(values, labels):
    validate(values, labels)
    n = len(values)
    groups = {}
    for y, z in zip(values, labels):
        count, total, squares = groups.get(z, (0, 0, 0))
        groups[z] = count + 1, total + y, squares + y*y
    mean = F(sum(values), n)
    total = F(sum(y*y for y in values), n) - mean**2
    within = sum((F(k, n) * (F(ss, k) - F(s, k)**2)
                  for k, s, ss in groups.values()), F(0))
    between = sum((F(k, n) * (F(s, k) - mean)**2
                   for k, s, _ in groups.values()), F(0))
    return total, within, between


def differences(values, labels):
    validate(values, labels)
    n = len(values)
    equal_pairs = {}
    totals = {}
    total = F(0)
    for i, (v, code) in enumerate(zip(values, labels)):
        totals.setdefault(code, []).append(v)
        for j in range(i):
            ss = (v - values[j])**2
            total += F(ss, n*n)
            if code == labels[j]:
                equal_pairs[code] = equal_pairs.get(code, 0) + ss
    within = sum((F(equal_pairs.get(code, 0), n*len(vals))
                  for code, vals in totals.items()), F(0))
    between = F(0)
    for l, r in combinations(totals.values(), 2):
        k, m = len(l), len(r)
        gap_numerator = m*sum(l) - k*sum(r)
        between += F(gap_numerator**2, n*n*k*m)
    return total, within, between


def main():
    examples = (
        ((0, 0, 4, 4), (0, 0, 1, 1), (F(4), F(0), F(4))),
        ((0, 0, 4, 4), (0, 1, 0, 1), (F(4), F(4), F(0))),
        ((-2, 0, 4), (0, 0, 1), (F(56, 9), F(2, 3), F(50, 9))),
        ((7,), (3,), (F(0), F(0), F(0))),
        ((7, 7), (0, 2), (F(0), F(0), F(0))),
    )
    for vals, labs, target in examples:
        require(moments(vals, labs) == differences(vals, labs) == target, "worked")
    cases = 0
    for n in range(1, 6):
        for vals, labs in product(product((-1, 0, 2), repeat=n),
                                  product((0, 1), repeat=n)):
            out = moments(vals, labs)
            require(out == differences(vals, labs) and out[0] == out[1] + out[2],
                    "finite identity")
            require(out == differences(vals[::-1], labs[::-1]), "same-frame permutation")
            cases += 1
    for method in (moments, differences):
        for vals, labs in (((), ()), ((1,), (0, 1)), ((1,), (-1,)),
                           ((1.0,), (0,))):
            try:
                method(vals, labs)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(examples)} finite_cases={cases} negatives=8 exact=1")


if __name__ == "__main__":
    main()
