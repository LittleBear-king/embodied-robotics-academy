from itertools import combinations, product


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(values, target):
    require(type(target) is int and target >= 0, "target")
    require(all(type(v) is int and v > 0 for v in values), "coupon")


def enumerate_best(values, target):
    validate(values, target)
    population = range(len(values))
    for n in range(len(values) + 1):
        found = tuple(idx for idx in combinations(population, n)
                      if sum(values[i] for i in idx) == target)
        if found:
            return n, len(found), found[0]
    return None


def dynamic(values, target):
    validate(values, target)
    states = {0: (0, 1, ())}
    for i, value in enumerate(values):
        next_states = dict(states)
        for subtotal, (size, count, witness) in states.items():
            new = subtotal + value
            if new > target:
                continue
            candidate = size + 1, count, witness + (i,)
            previous = next_states.get(new)
            if previous is None or previous[0] > candidate[0]:
                next_states[new] = candidate
            elif previous[0] == candidate[0]:
                next_states[new] = (previous[0], previous[1] + count,
                                    min(previous[2], candidate[2]))
        states = next_states
    return states.get(target)


def main():
    examples = (
        ((1, 1, 2, 2), 3, (2, 4, (0, 2))),
        ((5, 4, 4), 8, (2, 1, (1, 2))),
        ((4, 6), 9, None),
        ((1, 1, 2), 2, (1, 1, (2,))),
        ((), 0, (0, 1, ())),
    )
    for vals, target, expect in examples:
        require(enumerate_best(vals, target) == dynamic(vals, target) == expect, "worked")
    cases = 0
    for n in range(7):
        for vals in product(range(1, 4), repeat=n):
            for target in range(sum(vals) + 2):
                require(enumerate_best(vals, target) == dynamic(vals, target),
                        "disagreement")
                cases += 1
    for method in (enumerate_best, dynamic):
        for vals, target in (((1,), -1), ((0, 2), 2), ((-1,), 0)):
            try:
                method(vals, target)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(examples)} finite_cases={cases} negatives=6 exact=1")


if __name__ == "__main__":
    main()
