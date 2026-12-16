from itertools import combinations, product


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(columns, outcome, limit):
    require(len(columns) > 0 and len(outcome) > 0, "frame")
    width = len(outcome)
    require(all(x in (0, 1) for x in outcome), "outcome")
    require(all(len(c) == width and all(x in (0, 1) for x in c) for c in columns),
            "columns")
    require(type(limit) is int and 0 <= limit <= len(columns), "limit")


def enumerate_sets(columns, outcome, limit):
    validate(columns, outcome, limit)
    answers = []
    for k in range(limit + 1):
        for ids in combinations(range(len(columns)), k):
            predicted = tuple(int(any(columns[i][j] for i in ids))
                              for j in range(len(outcome)))
            if predicted == outcome:
                answers.append(ids)
    return tuple(answers)


def filter_and_cover(columns, outcome, limit):
    validate(columns, outcome, limit)
    size = len(outcome)
    required = frozenset(j for j in range(size) if outcome[j])
    allowed = []
    for i, c in enumerate(columns):
        support = frozenset(j for j, x in enumerate(c) if x)
        if support <= required:
            allowed.append((i, support))
    suffix = [frozenset() for _ in range(len(allowed) + 1)]
    for k in reversed(range(len(allowed))):
        suffix[k] = suffix[k + 1] | allowed[k][1]
    answers = []

    def walk(k, ids, covered):
        if not required <= covered | suffix[k]:
            return
        if covered == required:
            answers.append(ids)
        if len(ids) >= limit:
            return
        for j in range(k, len(allowed)):
            i, support = allowed[j]
            walk(j + 1, ids + (i,), covered | support)

    walk(0, (), frozenset())
    return tuple(sorted(answers, key=lambda ids: (len(ids), ids)))


def main():
    cols = ((1, 0), (0, 1), (1, 1), (0, 0))
    examples = (
        (cols, (1, 1), 1, ((2,),)),
        (cols, (1, 1), 2, ((2,), (0, 1), (0, 2), (1, 2), (2, 3))),
        (cols, (0, 0), 2, ((), (3,))),
        (cols, (1, 0), 1, ((0,),)),
        (cols, (0, 1), 0, ()),
    )
    for c, out, limit, expected in examples:
        require(enumerate_sets(c, out, limit) == filter_and_cover(c, out, limit)
                == expected, "worked")
    count = 0
    for m in range(1, 4):
        rows = tuple(product((0, 1), repeat=m))
        for n in range(1, 5):
            for c in product(rows, repeat=n):
                for out, limit in product(rows, range(n + 1)):
                    require(enumerate_sets(c, out, limit)
                            == filter_and_cover(c, out, limit), "disagreement")
                    count += 1
    for method in (enumerate_sets, filter_and_cover):
        for c, out, limit in ((cols, (1,), 1), (cols, (0, 2), 1), (cols, (0, 1), 5)):
            try:
                method(c, out, limit)
            except ValueError:
                pass
            else:
                raise RuntimeError("malformed input accepted")
    print(f"worked={len(examples)} finite_cases={count} negatives=6 exact=1")


if __name__ == "__main__":
    main()
