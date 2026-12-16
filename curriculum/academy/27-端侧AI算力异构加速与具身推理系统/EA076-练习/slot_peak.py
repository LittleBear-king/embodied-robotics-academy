from itertools import accumulate, combinations, product

ACTUAL = (
    ("A", "ref", 4, 0, 10), ("B", "draft", 3, 1, 5),
    ("C", "draft", 5, 4, 6), ("D", "final", 6, 5, 9),
    ("E", "loose", 2, 7, 9), ("F", "final", 2, 9, 10),
)
ALIASES = (("P", "C"), ("Q", "D"))
RESERVED = (("R", 2),)


def check(horizon, actual, aliases=(), reserve=()):
    if type(horizon) is not int or horizon <= 0:
        raise ValueError("bad observation range")
    names = set()
    for name, category, weight, start, end in actual:
        if (not name or name in names or not category or type(weight) is not int
                or weight <= 0 or type(start) is not int or type(end) is not int
                or not 0 <= start < end <= horizon):
            raise ValueError("bad actual card")
        names.add(name)
    targets = names.copy()
    for name, target in aliases:
        if not name or name in names or target not in targets:
            raise ValueError("bad alias")
        names.add(name)
    for name, weight in reserve:
        if not name or name in names or type(weight) is not int or weight <= 0:
            raise ValueError("bad reservation")
        names.add(name)


def scan(horizon, actual, aliases=(), reserve=()):
    check(horizon, actual, aliases, reserve)
    delta = [0] * (horizon + 1)
    for _, _, weight, start, end in actual:
        delta[start] += weight
        delta[end] -= weight
    total = tuple(accumulate(delta))
    if total[-1] != 0:
        raise RuntimeError("unbalanced last boundary")
    return total[:-1]


def direct(horizon, actual):
    return tuple(sum(w for _, _, w, start, end in actual if start <= t < end)
                 for t in range(horizon))


def peaks(curve):
    value = max(curve)
    return value, tuple(i for i, x in enumerate(curve) if x == value)


def without(actual, *names):
    return tuple(row for row in actual if row[0] not in names)


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


whole = scan(10, ACTUAL, ALIASES, RESERVED)
require(whole, (4, 7, 7, 7, 12, 15, 10, 12, 12, 6), "manual curve")
require(whole, direct(10, ACTUAL), "independent fixture")
require(whole, scan(10, ACTUAL), "alias and reserve do not count")
require(peaks(whole), (15, (5,)), "full peak")
sampled = tuple(whole[t] for t in (0, 3, 6, 9))
require(sampled, (4, 7, 10, 6), "sampled")
changes = [peaks(scan(10, without(ACTUAL, *ids))) for ids in
           (("C",), ("D",), ("C", "D"))]
require(changes, [(12, (7, 8)), (12, (4,)), (7, (1, 2, 3, 4))], "counterfactual")
require(peaks(scan(4, ())), (0, (0, 1, 2, 3)), "empty actual")
touch = (("u", "set", 7, 0, 3), ("v", "set", 9, 3, 5))
require(scan(5, touch), (7, 7, 7, 9, 9), "shared boundary")

cases = 0
intervals = list(combinations(range(5), 2))
for i1, i2, w1, w2 in product(intervals, intervals, range(1, 4), range(1, 4)):
    card = (("u", "left", w1, *i1), ("v", "right", w2, *i2))
    trace = scan(4, card)
    require(trace, direct(4, card), "direct matrix")
    require(trace, scan(4, card[::-1]), "input permutation")
    for name, _, weight, _, _ in card:
        reduced = scan(4, without(card, name))
        require(all(0 <= a - b <= weight for a, b in zip(trace, reduced)),
                True, "per-run removal bound")
        relief = max(trace) - max(reduced)
        require(0 <= relief <= weight, True, "peak removal bound")
    cases += 1

bad = [lambda: scan(0, ()),
       lambda: scan(10, ACTUAL + ACTUAL[:1]),
       lambda: scan(3, (("A", "ref", 1, 1, 1),)),
       lambda: scan(10, ACTUAL, (("P", "missing"),)),
       lambda: scan(10, ACTUAL, ALIASES, (("A", 2),)),
       lambda: scan(3, (("X", "ref", 1, 2, 4),))]
for probe in bad:
    try:
        probe()
    except ValueError:
        continue
    raise RuntimeError("error row not rejected")

print("whole", *whole)
print("sampled", *sampled)
print("full_peak=15 at=5")
for name, (value, times) in zip(("C", "D", "CD"), changes):
    print(f"without={name} peak={value} reduction={15 - value} at=" +
          ",".join(map(str, times)))
print(f"matrix={cases} invalid={len(bad)}")
