"""Fixed paper token exercise, deterministic and offline."""
from itertools import product

TARGET = set("ABC")


def equal(a, b, label):
    if a != b:
        raise ValueError(f"{label}: {a!r} != {b!r}")


def sequential(rows, capacity):
    keys = [key for key, _, _ in rows]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate token")
    if not TARGET.issubset(keys):
        raise ValueError("missing token")
    states, rejected = {}, set()
    for key, kind, matching in sorted(rows):
        if key not in TARGET:
            rejected.add(key)
        elif kind == "normal":
            states[key] = "ordinary"
        elif capacity == 0:
            states[key] = "unreviewed"
        else:
            capacity -= 1
            states[key] = "resolved" if kind == "supplement" and matching else "unresolved"
    return states, rejected


def by_set(rows, capacity):
    ordinary = {key for key, kind, _ in rows if key in TARGET and kind == "normal"}
    supporting = {key for key, kind, match in rows if key in TARGET and kind == "supplement" and match}
    exceptional = TARGET - ordinary
    reviewed = set(sorted(exceptional)[:capacity])
    resolved = supporting & reviewed
    groups = (ordinary, resolved, reviewed - resolved, exceptional - reviewed)
    states = {key: name for group, name in zip(
        groups, ("ordinary", "resolved", "unresolved", "unreviewed")) for key in group}
    equal(sum(map(len, groups)), len(TARGET), "partition sizes")
    equal(set(states), TARGET, "target coverage")
    return states, {key for key, _, _ in rows} - TARGET


examined = 0
for kinds in product(("normal", "supplement", "conflict"), repeat=3):
    rows = tuple((key, kind, True) for key, kind in zip("ABC", kinds))
    for quota in range(4):
        expected = by_set(rows, quota)
        equal(sequential(rows, quota), expected, "independent comparison")
        equal(sequential(tuple(reversed(rows)), quota), expected, "input ordering")
        equal(sum(v in ("resolved", "unresolved") for v in expected[0].values()) <= quota,
              True, "capacity")
        examined += 1

sample = (("A", "conflict", True), ("B", "supplement", True), ("C", "normal", True))
equal(sequential(sample, 1), ({"A": "unresolved", "B": "unreviewed", "C": "ordinary"}, set()),
      "one review")
equal(sequential(sample, 2), ({"A": "unresolved", "B": "resolved", "C": "ordinary"}, set()),
      "two reviews")
mixed = sample[:1] + (("B", "supplement", False),) + sample[2:] + (("X", "normal", True),)
mixed_want = ({"A": "unresolved", "B": "unresolved", "C": "ordinary"}, {"X"})
equal(sequential(mixed, 2), mixed_want, "wrong edition and outside token")
equal(by_set(mixed, 2), mixed_want, "independent mixed")
for rows, message in ((sample + sample[:1], "duplicate token"), (sample[1:], "missing token")):
    try:
        sequential(rows, 1)
    except ValueError as error:
        equal(str(error), message, "invalid ledger rejection")
    else:
        raise ValueError(f"accepted {message}")
print(f"independent combinations: {examined}; wrong edition, outside token, duplicate, missing tested")
