from fractions import Fraction as F
from itertools import combinations, product


def require(ok, message):
    if not ok:
        raise ValueError(message)


def moments_enum(groups, sizes):
    require(len(groups) == len(sizes) > 0, "strata")
    require(all(0 < n <= len(g) for g, n in zip(groups, sizes)), "sample")
    total = sum(map(len, groups))
    results = []
    for samples in product(*(combinations(g, n) for g, n in zip(groups, sizes))):
        results.append(sum((F(len(g) * sum(s), n * total)
                            for g, n, s in zip(groups, sizes, samples)), F(0)))
    center = sum(results, F(0)) / len(results)
    return center, sum(((r - center)**2 for r in results), F(0)) / len(results)


def moments_formula(groups, sizes):
    require(len(groups) == len(sizes) > 0, "strata")
    require(all(0 < n <= len(g) for g, n in zip(groups, sizes)), "sample")
    total = sum(map(len, groups))
    variance = F(0)
    for g, n in zip(groups, sizes):
        count = len(g)
        if n == count:
            continue
        center = F(sum(g), count)
        spread = sum(((x - center)**2 for x in g), F(0)) / (count - 1)
        variance += F(count, total)**2 * (1 - F(n, count)) * spread / n
    return F(sum(map(sum, groups)), total), variance


def main():
    groups = ((0, 4), (0, 0, 0, 0, 0, 0))
    require(moments_enum(groups, (1, 1)) == (F(1, 2), F(1, 4)), "worked")
    require(moments_enum(groups, (2, 1)) == (F(1, 2), F(0)), "census")
    cases = 0
    for a, b in product(range(1, 5), repeat=2):
        for values in product((0, 1), repeat=a + b):
            group = (values[:a], values[a:])
            for na, nb in product(range(1, a + 1), range(1, b + 1)):
                sizes = (na, nb)
                require(moments_enum(group, sizes) == moments_formula(group, sizes),
                        "disagreement")
                cases += 1
    negatives = 0
    for method in (moments_enum, moments_formula):
        for sizes in ((), (0, 1), (3, 1)):
            try:
                method(groups, sizes)
            except ValueError:
                negatives += 1
            else:
                raise RuntimeError("missed invalid design")
    print(f"worked=2 finite_cases={cases} negatives={negatives} exact=1")


if __name__ == "__main__":
    main()
