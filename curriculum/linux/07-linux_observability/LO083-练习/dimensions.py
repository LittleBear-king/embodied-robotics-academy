import argparse
from collections import Counter
from itertools import product


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def bounded(rows, cap):
    normal = {}
    overflow = []
    for key, val in rows:
        if key in normal or len(normal) < cap:
            normal.setdefault(key, []).append(val)
        else:
            overflow.append(val)
    return {k: (len(v), sum(v)) for k, v in normal.items()}, (len(overflow), sum(overflow))


def independent(rows, cap):
    keep = tuple(dict.fromkeys(k for k, _ in rows))[:cap]
    split = {k: tuple(v for a, v in rows if a == k) for k in keep}
    outside = [v for k, v in rows if k not in keep]
    return {k: (len(v), sum(v)) for k, v in split.items()}, (len(outside), sum(outside))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    a, b, c, d, e = (("app", "good", "usual"), ("app", "unknown", "burst"),
                     ("peer", "good", "usual"), ("peer", "unknown", "burst"),
                     ("app", "good", "burst"))
    rows = ((a, 2), (a, 4), (b, 6), (c, 3), (d, 8), (d, 9))
    alternate = (*rows[:4], (e, 8), (e, 9))
    active = len({k for k, _ in rows})
    identity = len({(*k, i) for i, (k, _) in enumerate(rows, 1)})
    bound = 2**3
    buckets = tuple(sum(v <= edge for _, v in rows) for edge in (4, 7)) + (len(rows),)
    check((bound, active, identity, buckets) == (8, 4, 6, (3, 4, 6)), "budget mismatch")
    limited = bounded(rows, 2)
    check(limited == ({a: (2, 6), b: (1, 6)}, (3, 20)), "overflow error")
    check(bounded(alternate, 2) == limited == independent(rows, 2), "world reports differ")
    check(Counter(k[0] for k,_ in rows)["app"] == 3 and
          Counter(k[0] for k,_ in alternate)["app"] == 5, "world hidden difference absent")
    reverse = bounded(rows[::-1], 2)
    check(reverse != limited, "order should differ")
    check(tuple(map(sum, zip(*reverse[0].values(), reverse[1]))) == (6, 32), "reverse totals")
    grid = 0
    for groups in product(range(3), repeat=4):
        fixture = tuple(zip(groups, (1, 3, 4, 8)))
        for limit in range(4):
            observed = bounded(fixture, limit)
            check(observed == independent(fixture, limit), "grid partition mismatch")
            check(tuple(map(sum, zip(*observed[0].values(), observed[1]))) == (4, 16), "grid conservation")
            grid += 1
    check(grid == 324, "coverage mismatch")
    print(f"contract=LO083-v1 bound={bound} dimensions={active} identity={identity} "
          f"classic={active*5}/{identity*5} buckets=3/4/6 count=6 sum=32 "
          f"overflow=3/20 hidden_app=3/5 grid={grid}")


if __name__ == "__main__":
    main()

