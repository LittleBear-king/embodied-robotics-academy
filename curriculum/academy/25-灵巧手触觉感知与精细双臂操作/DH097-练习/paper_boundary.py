from itertools import product

STATES = ("pass", "fail", "missing", "unaligned")
DOMAIN = ("plain-L", "plain-R", "marked-L", "marked-R")
OUT = {"pass": (1,), "fail": (0,), "missing": (0, 1), "unaligned": (0, 1)}

def interval(rows, group):
    lower = sum(rows[i] == "pass" for i in group)
    upper = sum(rows[i] != "fail" for i in group)
    return lower, upper

def worlds(rows, group):
    scores = []
    for assignment in product(*(OUT[x] for x in rows)):
        selected = tuple(assignment[i] for i in group)
        scores.append(selected.count(1))
    return min(scores), max(scores)

def main():
    count = 0
    for rows in product(STATES, repeat=len(DOMAIN)):
        for mask in range(1, 1 << len(DOMAIN)):
            group = tuple(i for i in range(len(DOMAIN)) if mask & (1 << i))
            if interval(rows, group) != worlds(rows, group):
                raise RuntimeError("mismatched evidence bounds")
            count += 1
    checks = [
        (("pass","pass","fail","fail"), (0,1), (2,2)),
        (("pass","missing","fail","fail"), (0,1), (1,2)),
        (("pass","unaligned","fail","fail"), (0,1), (1,2)),
        (("pass","pass","fail","fail"), (0,1,2,3), (2,2)),
        (("pass","pass","missing","unaligned"), (0,1,2,3), (2,4)),
        (("fail","missing","fail","fail"), (0,1), (0,1)),
        (("missing","missing","unaligned","unaligned"), (0,1,2,3), (0,4)),
    ]
    for rows, group, expected in checks:
        if interval(rows, group) != expected or worlds(rows, group) != expected:
            raise RuntimeError("named teaching case")
    print(f"ledgers=256 domains_per_ledger=15 comparisons={count} named={len(checks)}")

if __name__ == "__main__":
    main()
