"""Finite, synthetic picture-book contract check; no outside inputs."""

from itertools import combinations, product

LABELS = (0, 1, 2)
SUBSETS = tuple(
    frozenset(choice)
    for width in range(4)
    for choice in combinations(LABELS, width)
)


def require(condition, details):
    if not condition:
        raise RuntimeError(details)


def validate(old, new):
    if len(old) != 3 or len(new) != 3:
        raise ValueError("exactly three declared catalogue positions required")
    for is_old, table in ((True, old), (False, new)):
        for row in table:
            if row is None:
                continue
            if not row.issubset(LABELS) or (is_old and not row):
                raise ValueError("unknown label or impossible baseline")


def findings(old, new):
    validate(old, new)
    issues = []
    for i, (permitted, offered) in enumerate(zip(old, new)):
        if permitted is None:
            continue
        if offered is None:
            issues.append(("scope", i, None))
        elif not offered:
            issues.append(("empty", i, None))
        else:
            issues.extend(("label", i, j) for j in sorted(offered - permitted))
    return tuple(issues)


def board(old, new):
    for i in range(3):
        if old[i] is None:
            continue
        row = new[i]
        if row is None or not any(j in row for j in LABELS):
            return False
        for j in LABELS:
            if j in row and j not in old[i]:
                return False
    return True


def main():
    a, b, c = map(lambda j: frozenset((j,)), LABELS)
    empty = frozenset()
    base = (a, a | b, None)
    fixed = (
        ((a, b, c), ()),
        ((a, None, None), (("scope", 1, None),)),
        ((a, empty, None), (("empty", 1, None),)),
        ((a, a | c, None), (("label", 1, 2),)),
        ((a | b, a, None), (("label", 0, 1),)),
        (base, ()),
    )
    for offered, expected in fixed:
        require(findings(base, offered) == expected, ("fixture", offered))
        require(board(base, offered) == (not expected), ("manual board", offered))
    print("fixed: pass scope empty forbidden forbidden pass")
    middle, final = (a, b, None), (a, a, None)
    require(not findings(base, middle) and not findings(base, final), "old base")
    require(findings(middle, final) == (("label", 1, 0),), "middle base")
    print("old comparison passes; middle comparison fails")
    rival = (b, a | b, None)
    for possible in (None,) + SUBSETS:
        offered = (possible, a, None)
        require(findings(base, offered) or findings(rival, offered), "joint impossibility")
    print("two baselines: no common ordinary-card receipt")
    rejects = 0
    for old, new in ((base, (a, a)), (base, (a, frozenset((9,)), None)), ((a, empty, None), base)):
        try:
            findings(old, new)
        except ValueError:
            rejects += 1
        else:
            raise RuntimeError("invalid catalogue accepted")
    compared = 0
    for x, y in product(SUBSETS[1:], repeat=2):
        old = (x, y, None)
        for new in product((None,) + SUBSETS, repeat=3):
            require((not findings(old, new)) == board(old, new), (old, new))
            compared += 1
    require(compared == 35721 and rejects == 3, "wrong coverage")
    print(f"matrix comparisons={compared}; invalid catalogues rejected={rejects}")


if __name__ == "__main__":
    main()
