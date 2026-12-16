from itertools import product


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pairs(old, new):
    require(len(old) == len(new) > 0, "same frozen roster required")
    return tuple((i, j) for i, a in enumerate(new) for j in range(i)
                 if a == new[j] and old[i] != old[j])


def groups(old, new):
    require(len(old) == len(new) > 0, "same frozen roster required")
    seen = {}
    for i, (a, b) in enumerate(zip(old, new)):
        seen.setdefault(b, {}).setdefault(a, []).append(i)
    result = []
    for by_old in seen.values():
        previous = []
        for indices in by_old.values():
            result.extend((max(i, j), min(i, j)) for j in previous for i in indices)
            previous.extend(indices)
    return tuple(sorted(result))


def main():
    cases = [
        (("r", "b"), ("x", "x"), ((1, 0),)),
        (("r", "r"), ("x", "y"), ()),
        (("r", "b"), ("b", "r"), ()),
        (("r", "b", "r", "g"), ("x", "x", "y", "x"),
         ((1, 0), (3, 0), (3, 1))),
    ]
    for old, new, expect in cases:
        require(pairs(old, new) == groups(old, new) == expect, "worked")
    count = 0
    for n in range(1, 6):
        strings = list(product(range(3), repeat=n))
        for old, new in product(strings, repeat=2):
            require(pairs(old, new) == groups(old, new), "finite disagreement")
            count += 1
    for audit in (pairs, groups):
        for old, new in (((), ()), ((1,), ()), ((1, 2), (1,))):
            try:
                audit(old, new)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid roster accepted")
    print(f"worked={len(cases)} finite_cases={count} negatives=6 exact=1")


if __name__ == "__main__":
    main()
