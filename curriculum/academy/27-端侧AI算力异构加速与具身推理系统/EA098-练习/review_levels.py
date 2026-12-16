"""Three-stage audit of an invented booklet; no external inputs."""

from itertools import product

LEVELS = ((0, 1), (2, 3), (4, 5))
PASS, UNKNOWN, FAIL = "pass", "unknown", "fail"
STATES = (PASS, UNKNOWN, FAIL)


def check(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def from_records(version, records):
    rows = {}
    for item, revision, state in records:
        if type(item) is not int or item not in range(6) or state not in STATES:
            raise ValueError("invalid evidence row")
        identity = item, revision
        if identity in rows:
            raise ValueError("duplicate evidence for one item and revision")
        rows[identity] = state
    return tuple(rows.get((i, version), UNKNOWN) for i in range(6))


def scan_prefix(states, allowed):
    level = 0
    for group in LEVELS:
        if not all(states[i] in allowed for i in group):
            break
        level += 1
    return level


def by_scan(states):
    return scan_prefix(states, (PASS,)), scan_prefix(states, (PASS, UNKNOWN))


def by_prefix_set(states):
    possible_lower = [i for i in range(4) if all(s == PASS for s in states[:i * 2])]
    possible_upper = [i for i in range(4) if FAIL not in states[:i * 2]]
    return max(possible_lower), max(possible_upper)


def review(states):
    bounds = by_scan(states)
    check(bounds == by_prefix_set(states), (states, bounds))
    check(0 <= bounds[0] <= bounds[1] <= 3, ("invalid range", bounds))
    return bounds


def main():
    a = (PASS, PASS, PASS, UNKNOWN, PASS, PASS)
    b = (PASS, PASS, FAIL, UNKNOWN, PASS, PASS)
    c = (PASS, UNKNOWN, PASS, PASS, PASS, FAIL)
    d = (PASS,) * 6
    e = (UNKNOWN,) + (PASS,) * 5
    check(tuple(map(review, (a, b, c, d, e))) == ((1, 3), (1, 1), (0, 2), (3, 3), (0, 3)), "fixed booklets")
    print("A-E bounds: 1..3 1..1 0..2 3..3 0..3")
    current = tuple((i, "two", PASS) for i in range(6) if i != 3)
    extra_old = current + ((3, "one", PASS),)
    check(review(from_records("two", extra_old)) == (1, 3), "stale evidence")
    check(review(from_records("two", extra_old + ((3, "two", PASS),))) == (3, 3), "current evidence")
    print("old-version row does not replace missing current evidence")
    rejects = 0
    for records in (
        ((6, "two", PASS),),
        ((0, "two", PASS), (0, "two", FAIL)),
        ((0, "two", "uncheckedish"),),
    ):
        try:
            from_records("two", records)
        except ValueError:
            rejects += 1
        else:
            raise RuntimeError("invalid record accepted")
    matrices = changes = 0
    for states in product(STATES, repeat=6):
        low, high = review(states)
        matrices += 1
        for i, state in enumerate(states):
            if state != UNKNOWN:
                continue
            a_low, a_high = review(states[:i] + (PASS,) + states[i + 1:])
            f_low, f_high = review(states[:i] + (FAIL,) + states[i + 1:])
            check(a_low >= low and a_high == high, ("positive completion", states, i))
            check(f_low == low and f_high <= high, ("negative completion", states, i))
            changes += 2
    check((matrices, changes, rejects) == (729, 2916, 3), "matrix coverage")
    print(f"matrices={matrices}; completion checks={changes}; invalid records rejected={rejects}")


if __name__ == "__main__":
    main()
