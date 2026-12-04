"""Fixed fabricated occupations; no real measurement or file input."""
import argparse
from itertools import product

# A/B: release, ready, first attributed task execution, finish.
EDGES = (0, 1, 5, 10)
A = ("prep", "soft", "soft", "other", "unknown", "task", "task", "task", "soft", "task")
B = ("prep", "other", "other", "other", "unknown", "task", "task", "task", "other", "task")
REMOTE_A = ((7, 8),)
REMOTE_B = ((1, 3), (7, 8), (8, 9))


def overlap(a, b, c, d):
    return max(0, min(b, d) - max(a, c))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def tally(slots, remote):
    release, ready, first, finish = EDGES
    before = slots[ready:first]
    after = slots[first:finish]
    return (
        ready-release, first-ready, finish-first,
        before.count("soft"), before.count("other"), before.count("unknown"),
        after.count("task"), after.count("soft"), after.count("other"),
        sum(overlap(ready, first, l, h) for l, h in remote),
        sum(overlap(first, finish, l, h) for l, h in remote),
    )


def run():
    a, b = tally(A, REMOTE_A), tally(B, REMOTE_B)
    require(a == (1, 4, 5, 2, 1, 1, 4, 1, 0, 0, 1))
    require(b == (1, 4, 5, 0, 3, 1, 4, 0, 1, 2, 2))
    require(sum(a[:3]) == sum(b[:3]) == 10)
    require(sum(a[3:6]) == sum(b[3:6]) == 4)
    require(sum(a[6:9]) == sum(b[6:9]) == 5)
    require(overlap(1, 5, 5, 9) == 0)
    require(overlap(1, 5, 3, 3) == 0)
    require(overlap(1, 5, 0, 9) == 4)
    tested = 0
    for a0, a1, b0, b1 in product(range(9), repeat=4):
        if a0 > a1 or b0 > b1:
            continue
        require(overlap(a0, a1, b0, b1) == len(set(range(a0, a1)) & set(range(b0, b1))))
        tested += 1
    require(tested == 2025)
    return "LO058 offline: A/B response=10/10 wait=4/4; local soft in wait=2/0 and after=1/0; remote in wait=0/2; task after=4/4; interval grid=2025"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    print(run())
