"""Check a fictional paper booklet, using only finite built-in constants."""

from itertools import combinations, product

ALLOWED = frozenset(range(4))
REQUIRED = frozenset((0, 1, 2))


def check(condition, evidence):
    if not condition:
        raise RuntimeError(evidence)


def validate(required, rows):
    if not required or not required.issubset(ALLOWED):
        raise ValueError("invalid mandatory-card set")
    evidence = {}
    for card, left, right in rows:
        if type(card) is not int or card not in ALLOWED or card in evidence:
            raise ValueError("unknown or duplicate card")
        if type(left) is not int or type(right) is not int:
            raise ValueError("integer columns required")
        evidence[card] = (left, right)
    return evidence


def sequential(required, rows):
    evidence = validate(required, rows)
    missing = []
    bad = []
    for card in sorted(required):
        if card not in evidence:
            missing.append(card)
        else:
            left, right = evidence[card]
            if left != right:
                bad.append((card, left, right))
    appendix = tuple(sorted(set(evidence) - required))
    return ("fail" if bad else "pending" if missing else "pass",
            tuple(missing), tuple(bad), appendix)


def by_sets(required, rows):
    all_evidence = {k for k, _, _ in rows}
    unequal = frozenset((k, l, r) for k, l, r in rows if l != r and k in required)
    missing = required - all_evidence
    appendix = all_evidence - required
    verdict = "fail" if unequal else "pass" if required <= all_evidence else "pending"
    return verdict, tuple(sorted(missing)), tuple(sorted(unequal)), tuple(sorted(appendix))


def review(required, rows):
    result = sequential(required, rows)
    check(result == by_sets(required, rows), (required, rows, result))
    return result


def main():
    a = ((0, 3, 3), (1, 2, 2), (2, 5, 5))
    b = ((0, 3, 3), (1, 2, 2), (3, 7, 7))
    c = ((0, 3, 3), (1, 2, 4))
    d = a + ((3, 7, 8),)
    for rows, expected in (
        (a, ("pass", (), (), ())),
        (b, ("pending", (2,), (), (3,))),
        (c, ("fail", (2,), ((1, 2, 4),), ())),
        (d, ("pass", (), (), (3,))),
    ):
        check(review(REQUIRED, rows) == expected, rows)
        check(review(REQUIRED, rows[::-1]) == expected, "input row order")
    check(review(REQUIRED, c + ((2, 5, 5),)) == ("fail", (), ((1, 2, 4),), ()), "completion does not erase counterexample")
    check(review(REQUIRED, b + ((2, 5, 5),))[0] == "pass", "one consistent completion")
    check(review(REQUIRED, b + ((2, 5, 6),))[0] == "fail", "another consistent completion")
    print("fixed submissions: pass pending fail pass; appendix does not replace required cards")
    invalid = 0
    for required, rows in (
        (REQUIRED, a + ((4, 7, 7),)),
        (REQUIRED, a + ((0, 7, 7),)),
        (REQUIRED, ((0, 3, False),)),
        (frozenset(), a),
    ):
        try:
            review(required, rows)
        except ValueError:
            invalid += 1
        else:
            raise RuntimeError("invalid submission accepted")
    checked = 0
    for size in range(1, 5):
        for required in map(frozenset, combinations(range(4), size)):
            for states in product((0, 1, 2), repeat=4):
                rows = tuple((card, 1, state) for card, state in enumerate(states) if state)
                review(required, rows)
                checked += 1
    check((checked, invalid) == (1215, 4), "incomplete coverage")
    print(f"independent comparisons={checked}; invalid submissions rejected={invalid}")


if __name__ == "__main__":
    main()
