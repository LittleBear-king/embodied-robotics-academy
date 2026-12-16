from itertools import combinations, product

HYPOTHESES = ("correct", "upper", "all", "unique", "skip_lower")
FIXTURE = {
    "A": (2, 5, ((3, "R"), (5, "R"), (4, "B")), 2),
    "B": (2, 5, ((3, "R"), (3, "R"), (4, "R"), (3, "B")), 3),
    "C": (2, 5, ((1, "R"), (3, "R")), 1),
    "D": (2, 5, ((3, "R"), (5, "R"), (3, "B"), (4, "B")), 2),
}
# Row position supplies the unique paper identity; repeated positions are distinct.


def predictions(case):
    lo, hi, rows, actual = case
    if (type(lo) is not int or type(hi) is not int or not 0 <= lo < hi
            or type(actual) is not int or not 0 <= actual <= len(rows)):
        raise ValueError("bad observed question")
    for tick, label in rows:
        if type(tick) is not int or tick < 0 or label not in ("R", "B"):
            raise ValueError("bad paper row")
    open_rows = [c for t, c in rows if lo <= t < hi]
    inclusive_red = [t for t, c in rows if c == "R" and lo <= t <= hi]
    values = (open_rows.count("R"), len(inclusive_red), len(open_rows),
              len(set(inclusive_red)), sum(c == "R" and t <= hi for t, c in rows))
    return dict(zip(HYPOTHESES, values))


def minimum(witnesses, target):
    names = sorted(witnesses)
    for n in range(len(names) + 1):
        covers = []
        for group in combinations(names, n):
            evidence = set()
            for name in group:
                evidence.update(witnesses[name])
            if target <= evidence:
                covers.append(group)
        if covers:
            return n, tuple(covers)
    return None, ()


def independent_matrix(witnesses, target):
    names = sorted(witnesses)
    feasible = []
    for flags in product((False, True), repeat=len(names)):
        chosen = tuple(name for name, flag in zip(names, flags) if flag)
        if all(any(h in witnesses[name] for name in chosen) for h in target):
            feasible.append(chosen)
    if not feasible:
        return None, ()
    smallest = min(map(len, feasible))
    return smallest, tuple(sorted(x for x in feasible if len(x) == smallest))


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


matrix = {key: predictions(case) for key, case in FIXTURE.items()}
hand = [(1, 2, 2, 2, 2), (3, 3, 4, 2, 3), (1, 1, 1, 1, 2), (1, 2, 3, 2, 2)]
require([tuple(row.values()) for row in matrix.values()], hand, "hand predictions")
witness = {name: {h for h, value in result.items() if value != FIXTURE[name][-1]}
           for name, result in matrix.items()}
target = set(HYPOTHESES) - {"upper"}
require(all("upper" not in ruled_out for ruled_out in witness.values()), True, "candidate remains")
require(minimum(witness, {"correct"}), (1, (("A",), ("D",))), "one deviation")
size, groups = minimum(witness, target)
require((size, groups), (3, (("A", "B", "C"), ("B", "C", "D"))), "finite narrowing")
require((size, groups), independent_matrix(witness, target), "independent fixture")
require(minimum(witness, set()), (0, ((),)), "no target")
require(minimum({"A": witness["A"]}, target), (None, ()), "no cover")

edges = tuple(product("abc", "xyz"))
cases = 0
for chosen in product((0, 1), repeat=len(edges)):
    tests = {name: set() for name in "abc"}
    for (name, suspect), check in zip(edges, chosen):
        if check:
            tests[name].add(suspect)
    require(minimum(tests, set("xyz")), independent_matrix(tests, set("xyz")),
            "subset matrix")
    cases += 1

invalid = [(2, 2, (), 0), (2, 5, ((3, "other"),), 0),
           (2, 5, ((-1, "R"),), 0), (2, 5, ((3, "R"),), 2)]
for case in invalid:
    try:
        predictions(case)
    except ValueError:
        continue
    raise RuntimeError("bad paper case accepted")

for name, row in matrix.items():
    print(name, "observed", FIXTURE[name][-1], "predicted", *row.values())
print("deviation_min=1 alternatives=A,D")
print("narrowing_min=3 alternatives=" + ",".join("".join(group) for group in groups))
print(f"matrix={cases} invalid={len(invalid)}")
