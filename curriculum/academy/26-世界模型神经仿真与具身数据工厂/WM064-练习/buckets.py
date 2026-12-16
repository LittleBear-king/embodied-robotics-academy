from collections import Counter, defaultdict
from fractions import Fraction as Q

# Wholly authored absolute errors (no data collection).
UNPAIRED = {"A": {"easy": (1, 1), "hard": (9, 9)},
            "B": {"easy": (9, 2), "hard": (1, 10)}}
# id, stratum, A error, B error
PAIRED = (("e1", "easy", 0, 2), ("e2", "easy", 3, 3),
          ("e3", "easy", 1, 2), ("h1", "hard", 9, 7))

def need(ok, reason):
    if not ok:
        raise ValueError(reason)

def micro(buckets):
    return Q(sum(n * err for n, err in buckets.values()),
             sum(n for n, _ in buckets.values()))

def std(buckets, weights):
    need(buckets.keys() == weights.keys(), "support")
    need(all(w >= 0 for w in weights.values()) and sum(weights.values()) == 1, "weights")
    return sum((weights[k] * err for k, (_, err) in buckets.items()), Q(0))

def expanded(buckets):
    seq = [err for n, err in buckets.values() for _ in range(n)]
    return Q(sum(seq), len(seq))

def paired(rows):
    seen = set()
    delt = defaultdict(list)
    for i, k, a, b in rows:
        need(i not in seen, "duplicate")
        seen.add(i)
        need(a is not None and b is not None, "missing")
        delt[k].append(a - b)
    group = {k: Q(sum(ls), len(ls)) for k, ls in delt.items()}
    cnt = Counter(r[1] for r in rows)
    all_delta = sum((cnt[k] * d for k, d in group.items()), Q(0)) / len(rows)
    macro = sum(group.values(), Q(0)) / len(group)
    direct = Q(sum(r[2] for r in rows) - sum(r[3] for r in rows), len(rows))
    need(all_delta == direct, "paired arithmetic")
    return group, all_delta, macro

def reject(fn, expected):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == expected, "wrong rejection")
    else:
        raise ValueError("bad acceptance")

def main():
    a, b = UNPAIRED["A"], UNPAIRED["B"]
    weights = {"easy": Q(1, 2), "hard": Q(1, 2)}
    need(all(a[k][1] < b[k][1] for k in a), "within stratum")
    need((micro(a), micro(b)) == (expanded(a), expanded(b)) == (Q(41, 5), Q(14, 5)), "micro")
    need((std(a, weights), std(b, weights)) == (5, 6), "common weights")
    group, d, m = paired(PAIRED)
    need(group == {"easy": -1, "hard": 2} and d == Q(-1, 4) and m == Q(1, 2), "paper differences")
    reject(lambda: paired(PAIRED + (PAIRED[0],)), "duplicate")
    reject(lambda: paired(PAIRED + (("h2", "hard", 8, None),)), "missing")
    reject(lambda: std(a, {"easy": Q(1)}), "support")
    reject(lambda: std(a, {"easy": Q(-1), "hard": Q(2)}), "weights")
    print("unpaired_mix A=41/5 B=14/5; shared_weights A=5 B=6")
    print("paired A-B easy=-1 hard=2; row=-1/4; bucket=1/2")
    print("duplicate, missing, support, weights rejected; entirely fictional errors")

if __name__ == "__main__":
    main()
