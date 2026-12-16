from itertools import combinations_with_replacement, product

KINDS = ("paper", "other")
PLAN = tuple((key, "paper", limit) for key, limit in zip("ABCDEFG", (2, 1, 2, 2, 1, 0, 1)))
BASE = (("A", "paper", 5, 6), ("B", "paper", 4, 5), ("C", "paper", 3, 5),
        ("D", "paper", 2, 2), ("E", "paper", 3, 3), ("F", "paper", 5, 5),
        ("Y", "paper", 0, 0))
CAND = (("A", "paper", 6, 7), ("B", "paper", 7, 8), ("C", "paper", 5, 7),
        ("E", "other", 3, 3), ("F", "paper", 3, 4), ("Z", "paper", 0, 0))


def index(rows):
    result = {}
    for key, units, lo, hi in rows:
        if (not key or key in result or units not in KINDS
                or type(lo) is not int or type(hi) is not int or not 0 <= lo <= hi):
            raise ValueError("invalid evidence")
        result[key] = units, lo, hi
    return result


def classify(blo, bhi, clo, chi, limit):
    lower, upper = clo - bhi, chi - blo
    if upper <= limit:
        return "pass", lower, upper
    if lower > limit:
        return "fail", lower, upper
    return "unknown", lower, upper


def aggregate(statuses):
    if not statuses or any(s not in ("pass", "fail", "unknown") for s in statuses):
        raise ValueError("invalid status scope")
    return ("fail" if "fail" in statuses else "blocked" if "unknown" in statuses
            else "pass")


def gate(plan, baseline, candidate):
    bas, can = index(baseline), index(candidate)
    keys = set()
    rows = []
    for key, units, limit in sorted(plan):
        if not key or key in keys or units not in KINDS or type(limit) is not int or limit < 0:
            raise ValueError("bad planned item")
        keys.add(key)
        reasons = []
        for label, mapping in (("base", bas), ("candidate", can)):
            if key not in mapping:
                reasons.append(label + "_missing")
            elif mapping[key][0] != units:
                reasons.append(label + "_units")
        if reasons:
            rows.append((key, "unknown", None, None, "+".join(reasons)))
        else:
            status, lower, upper = classify(*bas[key][1:], *can[key][1:], limit)
            rows.append((key, status, lower, upper, "crosses" if status == "unknown" else "-"))
    return (rows, aggregate([row[1] for row in rows]), len(bas.keys() - keys),
            len(can.keys() - keys))


def enumerated(blo, bhi, clo, chi, limit):
    differences = {c - b for b in range(blo, bhi + 1) for c in range(clo, chi + 1)}
    flags = {value <= limit for value in differences}
    status = "pass" if flags == {True} else "fail" if flags == {False} else "unknown"
    return status, min(differences), max(differences)


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


rows, overall, fb, fc = gate(PLAN, BASE, CAND)
want = [("A", "pass", 0, 2, "-"), ("B", "fail", 2, 4, "-"),
        ("C", "unknown", 0, 4, "crosses"), ("D", "unknown", None, None, "candidate_missing"),
        ("E", "unknown", None, None, "candidate_units"), ("F", "pass", -2, -1, "-"),
        ("G", "unknown", None, None, "base_missing+candidate_missing")]
require((rows, overall, fb, fc), (want, "fail", 1, 1), "manual fixture")
require(gate(PLAN[::-1], BASE[::-1], CAND[::-1]), (rows, overall, fb, fc), "order")

intervals = tuple(combinations_with_replacement(range(4), 2))
matrix = 0
for b, c, limit in product(intervals, intervals, range(4)):
    require(classify(*b, *c, limit), enumerated(*b, *c, limit), "difference oracle")
    matrix += 1

fold_tests = 0
for length in range(1, 5):
    for states in product(("pass", "fail", "unknown"), repeat=length):
        weight = min({"fail": 0, "unknown": 1, "pass": 2}[x] for x in states)
        require(aggregate(states), ("fail", "blocked", "pass")[weight], "aggregation")
        fold_tests += 1

bad = [((), BASE, CAND), (PLAN + PLAN[:1], BASE, CAND),
       (PLAN, BASE + BASE[:1], CAND), (PLAN, (("A", "paper", 4, 2),), CAND),
       (PLAN, BASE, (("A", "typo", 1, 2),)), ((("A", "paper", -1),), BASE, CAND)]
for plan, baseline, candidate in bad:
    try:
        gate(plan, baseline, candidate)
    except ValueError:
        continue
    raise RuntimeError("bad paper not rejected")

for key, status, lo, hi, why in rows:
    print(key, status, "-" if lo is None else f"{lo}:{hi}", why)
print(f"overall={overall} foreign={fb}/{fc}")
print(f"matrix={matrix} folds={fold_tests} invalid={len(bad)}")
