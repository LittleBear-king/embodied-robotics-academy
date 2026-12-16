from itertools import combinations, product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(slots, rules):
    require(bool(slots) and len(slots) == len(set(slots)), "slot roster")
    require(len(rules) == len({label for label, _ in rules}), "rule roster")
    require(all(allowed <= set(slots) for _, allowed in rules), "foreign slot")


def enumerate_cores(slots, rules):
    validate(slots, rules)

    def matches(ids):
        return tuple(x for x in slots if all(x in rules[i][1] for i in ids))

    feasible = matches(range(len(rules)))
    cores = []
    for size in range(1, len(rules) + 1):
        for group in combinations(range(len(rules)), size):
            if matches(group):
                continue
            witnesses = [matches(tuple(j for j in group if j != i)) for i in group]
            if all(witnesses):
                cores.append((group, tuple(w[0] for w in witnesses)))
    return feasible, tuple(cores)


def intersect_and_prune(slots, rules):
    validate(slots, rules)
    indexes = {x: 1 << i for i, x in enumerate(slots)}
    full = (1 << len(slots)) - 1
    masks = [sum(indexes[x] for x in allowed) for _, allowed in rules]

    def area(ids):
        mask = full
        for i in ids:
            mask &= masks[i]
        return mask

    def first(mask):
        return slots[(mask & -mask).bit_length() - 1]

    feasible_mask = area(range(len(rules)))
    feasible = tuple(x for x in slots if indexes[x] & feasible_mask)
    cores = []

    def walk(start, prefix, covered):
        if covered == 0:
            witnesses = [area(j for j in prefix if j != i) for i in prefix]
            if all(witnesses):
                cores.append((prefix, tuple(first(w) for w in witnesses)))
            return
        for i in range(start, len(rules)):
            walk(i + 1, prefix + (i,), covered & masks[i])

    walk(0, (), full)
    return feasible, tuple(sorted(cores, key=lambda item: (len(item[0]), item[0])))


def main():
    cards = (0, 1, 2)
    exams = (
        ((("a", {0, 1}), ("b", {0, 2}), ("c", {1, 2})),
         ((), (((0, 1, 2), (2, 1, 0)),))),
        ((("a", {0, 1}), ("b", {1, 2})), ((1,), ())),
        ((("a", set()), ("b", {0}), ("c", {1})),
         ((), (((0,), (0,)), ((1, 2), (1, 0))))),
        ((), (cards, ())),
        ((("a", {1}), ("b", {0}), ("c", {0})),
         ((), (((0, 1), (0, 1)), ((0, 2), (0, 1))))),
    )
    for rules, want in exams:
        require(enumerate_cores(cards, rules) == intersect_and_prune(cards, rules) == want,
                "worked")
    masks = [{x for x, bit in zip(cards, bits) if bit} for bits in product((0, 1), repeat=3)]
    total = 0
    for n in range(5):
        for groups in product(masks, repeat=n):
            rules = tuple((str(i), g) for i, g in enumerate(groups))
            require(enumerate_cores(cards, rules) == intersect_and_prune(cards, rules),
                    "finite check")
            total += 1
    for method in (enumerate_cores, intersect_and_prune):
        for slots, rules in (((), ()), (cards, (("a", {8}),)),
                             (cards, (("a", {0}), ("a", {1})))):
            try:
                method(slots, rules)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(exams)} finite_cases={total} negatives=6 exact=1")


if __name__ == "__main__":
    main()
