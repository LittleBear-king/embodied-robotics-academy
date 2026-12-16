from collections import defaultdict
from itertools import combinations, product

SYMBOLS = {"R", "B"}
IDS = [("main", 1, name) for name in "ABCDEF"]
CATALOG = [(key, 2, 4, want) for key, want in zip(IDS, "RBRBRB")]
PAPERS = [(IDS[0], 2, "R"), (IDS[0], 2, "R"), (IDS[1], 3, "R"),
          (IDS[3], 1, "B"), (IDS[3], 5, "B"), (IDS[4], 2, "R"),
          (IDS[4], 4, "R"), (IDS[5], 4, "B"), (IDS[5], 6, "R"),
          (("main", 2, "A"), 3, "B"), (("alternate", 1, "C"), 3, "R")]


def validate(catalog, papers):
    ids = [key for key, _, _, _ in catalog]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate paper identity")
    for key, lo, hi, expect in catalog:
        if not key or type(lo) is not int or type(hi) is not int or not 0 <= lo <= hi or expect not in SYMBOLS:
            raise ValueError("invalid catalog")
    for key, time, token in papers:
        if not key or type(time) is not int or time < 0 or token not in SYMBOLS:
            raise ValueError("invalid paper")


def ledger(catalog, papers):
    validate(catalog, papers)
    buckets = defaultdict(list)
    keys = {key for key, _, _, _ in catalog}
    foreign = 0
    for key, time, token in papers:
        if key in keys:
            buckets[key].append((time, token))
        else:
            foreign += 1
    result = []
    for key, lo, hi, expect in sorted(catalog):
        available = buckets[key]
        valid = {(t, tok) for t, tok in available if lo <= t <= hi}
        early = sum(t < lo for t, _ in available)
        late = sum(t > hi for t, _ in available)
        if not available:
            state = "missing"
        elif not valid:
            state = "outside"
        elif len(valid) > 1:
            state = "conflict"
        else:
            state = "match" if next(iter(valid))[1] == expect else "different"
        result.append((key, state, len(available), len(valid), early, late, "not_run"))
    return result, foreign


def independent(catalog, papers):
    result = []
    for key, lo, hi, expect in sorted(catalog):
        all_rows = [(time, token) for got, time, token in papers if got == key]
        inside = [(t, x) for t, x in all_rows if t in range(lo, hi + 1)]
        distinct = sum(inside.index(row) == i for i, row in enumerate(inside))
        early = len([1 for t, _ in all_rows if t in range(lo)])
        late = len(all_rows) - len(inside) - early
        if any(a != b for a, b in combinations(inside, 2)):
            status = "conflict"
        elif inside:
            status = "match" if all(tok == expect for _, tok in inside) else "different"
        elif all_rows:
            status = "outside"
        else:
            status = "missing"
        result.append((key, status, len(all_rows), distinct, early, late, "not_run"))
    return result


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


result, foreign = ledger(CATALOG, PAPERS)
hand = [("match", 2, 1, 0, 0), ("different", 1, 1, 0, 0),
        ("missing", 0, 0, 0, 0), ("outside", 2, 0, 1, 1),
        ("conflict", 2, 2, 0, 0), ("match", 2, 1, 0, 1)]
require([row[1:-1] for row in result], hand, "hand catalog")
require(result, independent(CATALOG, PAPERS), "hand oracle")
require(foreign, 2, "foreign identity")
require(ledger([], PAPERS), ([], len(PAPERS)), "empty catalog")

matrix = 0
key = IDS[0]
eligible = tuple((key, t, token) for t, token in product(range(5), sorted(SYMBOLS)))
for lo, width, other in product(range(3), range(3), range(2)):
    catalog = [(key, lo, lo + width, "R")]
    for length in range(3):
        for group in product(eligible, repeat=length):
            extras = ((("main", 2, "A"), 3, "R"),) if other else ()
            rows = group + extras
            actual, out = ledger(catalog, rows)
            require(actual, independent(catalog, rows), "classification oracle")
            require(out, other, "foreign")
            require(ledger(catalog, rows[::-1]), (actual, out), "reorder")
            require(all(row[-1] == "not_run" for row in actual), True, "scope fence")
            matrix += 1

bad = [(CATALOG + CATALOG[:1], PAPERS), ([(key, 4, 2, "R")], PAPERS),
       (CATALOG, [(key, -1, "R")]), (CATALOG, [(key, 2, "unknown")])]
for catalog, papers in bad:
    try:
        ledger(catalog, papers)
    except ValueError:
        continue
    raise RuntimeError("invalid paper not rejected")

for key, state, count, usable, early, late, entity in result:
    print(key[-1], state, count, usable, early, late, entity)
print(f"foreign={foreign} matrix={matrix} invalid={len(bad)}")
