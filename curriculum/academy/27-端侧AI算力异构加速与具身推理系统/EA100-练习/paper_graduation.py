"""Paper-only evidence capstone. All states below are fictional."""

from itertools import product

LEAVES = "ABCDE"
STATES = ("yes", "unknown", "no")
PATHS = {"analysis": frozenset("ABE"), "enumeration": frozenset("CDE")}


def check(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def validate(record):
    if set(record) != set(LEAVES) or any(value not in STATES for value in record.values()):
        raise ValueError("expected exactly five known evidence states")


def proposition(a, b, c, d, e):
    return ((a and b) or (c and d)) and e


def extremes(record):
    validate(record)
    lo = proposition(*(record[k] == "yes" for k in LEAVES))
    hi = proposition(*(record[k] != "no" for k in LEAVES))
    return "pass" if lo else "pending" if hi else "fail"


def by_routes(record):
    positive = {k for k, v in record.items() if v == "yes"}
    negative = {k for k, v in record.items() if v == "no"}
    accepted = tuple(name for name, group in PATHS.items() if group <= positive)
    blocked = {name: tuple(sorted(group & negative)) for name, group in PATHS.items()}
    verdict = "pass" if accepted else "fail" if all(blocked.values()) else "pending"
    return verdict, accepted, blocked


def completions(record):
    choices = ((False, True) if record[k] == "unknown" else (record[k] == "yes",)
               for k in LEAVES)
    outcomes = [proposition(*assignment) for assignment in product(*choices)]
    verdict = "pass" if all(outcomes) else "pending" if any(outcomes) else "fail"
    return verdict, len(outcomes)


def review(record):
    direct = extremes(record)
    route, accepted, blocked = by_routes(record)
    exhaustive, count = completions(record)
    check(direct == route == exhaustive, ("different verdicts", record))
    return direct, accepted, blocked, count


def main():
    rows = (
        ("yes", "yes", "unknown", "unknown", "yes"),
        ("yes", "unknown", "yes", "unknown", "yes"),
        ("yes", "no", "yes", "no", "yes"),
        ("yes", "yes", "yes", "yes", "no"),
        ("no", "unknown", "yes", "yes", "yes"),
        ("yes", "yes", "yes", "yes", "unknown"),
    )
    fixtures = [review(dict(zip(LEAVES, row))) for row in rows]
    check([r[0] for r in fixtures] == ["pass", "pending", "fail", "fail", "pass", "pending"], "fixed cases")
    check(fixtures[0][1] == ("analysis",) and fixtures[4][1] == ("enumeration",), "fixed routes")
    check(fixtures[3][2] == {"analysis": ("E",), "enumeration": ("E",)}, "common obstruction")
    print("fixed: pass pending fail fail pass pending")
    print("witness routes: 1 analysis; 5 enumeration; 4 both blocked by scope")
    invalid = 0
    valid = dict.fromkeys(LEAVES, "yes")
    for record in (
        {k: "yes" for k in "ABCD"},
        dict(valid, E="maybe"),
        dict(valid, F="yes"),
    ):
        try:
            review(record)
        except ValueError:
            invalid += 1
        else:
            raise RuntimeError("invalid evidence record accepted")
    matrices = total = extensions = 0
    for values in product(STATES, repeat=5):
        row = dict(zip(LEAVES, values))
        verdict, _, _, ways = review(row)
        total += ways
        matrices += 1
        for k in LEAVES:
            if row[k] != "unknown":
                continue
            for now in ("no", "yes"):
                changed = dict(row)
                changed[k] = now
                new = extremes(changed)
                check(verdict == "pending" or new == verdict, (row, changed))
                extensions += 1
    check((matrices, total, extensions, invalid) == (243, 1024, 810, 3), "wrong coverage")
    print(f"states={matrices}; completions={total}; extensions={extensions}; invalid={invalid}")


if __name__ == "__main__":
    main()
