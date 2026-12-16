from collections import Counter
from itertools import product

COLORS = ("R", "B")
HINTS = ("U", "N", "R", "B")


def read(row):
    if not row or type(row[0]) is not int or row[0] not in (1, 2):
        raise ValueError("unknown source version")
    version = row[0]
    if len(row) != version + 2:
        raise ValueError("source shape")
    color, count = row[1:3]
    hint = "U" if version == 1 else row[3]
    if (type(color) is not str or color not in COLORS or type(count) is not int
            or not 0 <= count <= (3 if version == 1 else 5)
            or type(hint) is not str or hint not in HINTS):
        raise ValueError("source domain")
    return color, count, hint


def write(state, target):
    if type(target) is not int or target not in (1, 2):
        raise ValueError("unknown target version")
    color, count, hint = state
    reasons = []
    if target == 1:
        if count > 3:
            reasons.append("count")
        if hint != "U":
            reasons.append("hint")
    if reasons:
        return None, tuple(reasons)
    if target == 1:
        return (1, color, count), ()
    return (2, color, count, hint), ()


def translate(row, target):
    return write(read(row), target)


def require(value, expected, label):
    if value != expected:
        raise RuntimeError(f"{label}: {value!r} != {expected!r}")


old = {(c, n, "U"): (1, c, n) for c, n in product(COLORS, range(4))}
new = {(c, n, h): (2, c, n, h) for c, n, h in product(COLORS, range(6), HINTS)}

for state, row in old.items():
    require(read(row), state, "old decode")
    require(translate(row, 1), (row, ()), "old identity")
    upgraded, reason = translate(row, 2)
    require((upgraded, reason), (new[state], ()), "old upgrade")
    require(translate(upgraded, 1), (row, ()), "old roundtrip")

reasons_count = Counter()
for state, row in new.items():
    require(read(row), state, "new decode")
    require(translate(row, 2), (row, ()), "new identity")
    written, reasons = translate(row, 1)
    reasons_count[reasons] += 1
    # Independent domain oracle: matches an enumerated old row, not a bound test.
    require(written, old.get(state), "old domain membership")
    if written is not None:
        require(read(written), state, "new semantic preservation")
        require(translate(written, 2), (row, ()), "new roundtrip on shared domain")

require(reasons_count, {(): 8, ("count",): 4, ("hint",): 24, ("count", "hint"): 12},
        "rejection partition")
require(translate((1, "R", 3), 2), ((2, "R", 3, "U"), ()), "hand up")
require(translate((2, "B", 0, "U"), 1), ((1, "B", 0), ()), "hand down")
require(translate((2, "R", 2, "N"), 1), (None, ("hint",)), "explicit no hint")
require(translate((2, "B", 5, "U"), 1), (None, ("count",)), "count only")
require(translate((2, "R", 4, "R"), 1), (None, ("count", "hint")), "both")
require(len({read((2, "R", 2, h)) for h in HINTS}), 4, "not collapsed")

invalid = [lambda: translate((3, "R", 2, "U"), 1),
           lambda: translate((1, "R", 4), 2),
           lambda: translate((2, "B", 1), 1),
           lambda: translate((1, "R", 1, "U"), 2),
           lambda: translate((2, "B", False, "U"), 1),
           lambda: translate((2, "R", 1, "unknown"), 1),
           lambda: translate((1, "B", 1), 3)]
for probe in invalid:
    try:
        probe()
    except ValueError:
        continue
    raise RuntimeError("invalid input not rejected")

print(f"old_domain={len(old)} new_domain={len(new)}")
print(f"upgrade={len(old)} downgrade={reasons_count[()]}")
print(f"count_only={reasons_count[('count',)]} hint_only={reasons_count[('hint',)]} "
      f"both={reasons_count[('count', 'hint')]}")
print(f"invalid={len(invalid)}")
