import json
from fractions import Fraction

# Synthetic intake rows: (id, generation, tick, score).
ROWS = (
    ("a", "blue", 2, 1), ("b", "blue", 3, 2),
    ("c", "blue", 4, 2), ("d", "blue", 5, 3),
    ("e", "blue", 6, 5), ("f", "blue", 7, 7),
    ("g", "blue", 8, 1), ("h", "blue", 9, 8),
)
# Evidence: id -> (generation, start inclusive, end exclusive, prepared).
EVIDENCE = {k: ("blue", t, t+1, k in "abcd")
            for k, _, t, _ in ROWS if k in "abcdef"}
EVIDENCE["h"] = ("blue", 8, 9, True)


def require(test, tag):
    if not test:
        raise ValueError(tag)


def classify(row, evidence):
    key, generation, tick, _ = row
    record = evidence.get(key)
    if record is None:
        return "unknown"
    rg, start, end, prepared = record
    if rg != generation or not start <= tick < end or type(prepared) is not bool:
        return "unknown"
    return "warm" if prepared else "cold"


def quantile(data, num, den):
    require(0 < num <= den, "quantile domain")
    if not data:
        return None
    rank = (len(data)*num + den-1)//den
    return sorted(data)[rank-1]


def cdf(data, threshold):
    return Fraction(sum(v <= threshold for v in data), len(data))


def main():
    require(len({r[0] for r in ROWS}) == len(ROWS), "row identity")
    bags = {kind: [] for kind in ("warm", "cold", "unknown")}
    for row in ROWS:
        bags[classify(row, EVIDENCE)].append(row[3])
    require(bags == {"warm": [1, 2, 2, 3], "cold": [5, 7],
                     "unknown": [1, 8]}, "eligibility and unknown")
    pooled = [r[3] for r in ROWS]
    known = bags["warm"] + bags["cold"]
    p75s = {k: quantile(v, 3, 4) for k, v in bags.items()}
    require(p75s == {"warm": 2, "cold": 7, "unknown": 8}, "rank")
    require(quantile(pooled, 3, 4) == quantile(known, 3, 4) == 5, "pooled")
    require(sum((Fraction(len(v), len(pooled))*cdf(v, 3)
                 for v in bags.values()), Fraction()) == cdf(pooled, 3) ==
            Fraction(5, 8), "composition")
    balanced = bags["warm"] + bags["cold"]*2
    warm_heavy = bags["warm"]*2 + bags["cold"]
    require(quantile(balanced, 3, 4) == 5 and quantile(warm_heavy, 3, 4) == 3,
            "composition-only shift")
    require(cdf(balanced, 3) == Fraction(1, 2) and
            cdf(warm_heavy, 3) == Fraction(4, 5), "composition counts")
    require(classify(ROWS[-1], EVIDENCE) == "unknown", "end boundary")
    require(classify(ROWS[0], {"a": ("old", 2, 3, True)}) == "unknown", "identity")
    require(classify(ROWS[0], {"a": ("blue", 2, 3, 1)}) == "unknown", "boolean")
    require(quantile([], 3, 4) is None, "empty cohort")
    require(cdf(pooled, 3) != cdf(known, 3), "denominator matters")
    print(json.dumps({"count": {k: len(v) for k, v in bags.items()},
                      "pooled_cdf_at_3": "5/8", "p75": p75s, "pooled_p75": 5,
                      "composition_p75": [5, 3]}, sort_keys=True))


if __name__ == "__main__":
    main()
