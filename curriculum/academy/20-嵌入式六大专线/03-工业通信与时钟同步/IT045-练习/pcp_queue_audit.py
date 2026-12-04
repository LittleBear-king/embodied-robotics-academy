from dataclasses import dataclass, replace
from itertools import product

UNKNOWN = object()
FIRST = {0: 0, 4: 1, 5: 1}
SECOND = {0: 0, 4: 0, 5: 1}


def queue(mark, policy, default=4):
    if mark is UNKNOWN:
        return None
    if mark is None:
        return policy.get(default)
    if type(mark) is not int or not 0 <= mark <= 7:
        raise ValueError("invalid mark")
    return policy.get(mark)


@dataclass(frozen=True)
class Card:
    name: str
    at: int
    work: int
    seq: int
    mark: object


def replay(cards, policy):
    if len({c.name for c in cards}) != len(cards):
        raise ValueError("duplicate name")
    if len({c.seq for c in cards}) != len(cards):
        raise ValueError("duplicate tie order")
    assigned = [(c, queue(c.mark, policy)) for c in cards]
    if any(c.at < 0 or c.work <= 0 or q is None for c, q in assigned):
        raise ValueError("incomplete fixture")
    t, out = 0, {}
    while assigned:
        ready = [r for r in assigned if r[0].at <= t]
        if not ready:
            t = min(c.at for c, _ in assigned)
            continue
        c, q = min(ready, key=lambda r: (-r[1], r[0].at, r[0].seq))
        assigned.remove((c, q))
        out[c.name] = (t, t + c.work, q)
        t += c.work
    return out


def verdict(bound, deadline, admitted_sample=None):
    if bound is not None and admitted_sample is not None and admitted_sample > bound:
        return "INCONSISTENT"
    if admitted_sample is not None and admitted_sample > deadline:
        return "VIOLATED"
    return "PROVED" if bound is not None and bound <= deadline else "UNPROVED"


def main():
    fixed = 0
    def eq(got, expected):
        nonlocal fixed
        assert got == expected, (got, expected)
        fixed += 1

    def invalid(fn):
        nonlocal fixed
        try:
            fn()
        except ValueError:
            fixed += 1
        else:
            raise AssertionError("expected rejection")

    bulk = Card("bulk", 0, 40, 0, 0)
    view = Card("preview", 1, 8, 1, 4)
    ctl = Card("feedback", 1, 10, 2, 5)
    eq(queue(None, FIRST), 1)
    eq(queue(0, FIRST), 0)
    eq(queue(UNKNOWN, FIRST), None)
    eq(queue(7, FIRST), None)
    eq(queue(4, FIRST), 1)
    eq(queue(4, SECOND), 0)
    invalid(lambda: queue(8, FIRST))
    invalid(lambda: queue(True, FIRST))
    invalid(lambda: replay([ctl, ctl], FIRST))
    invalid(lambda: replay([ctl, replace(view, seq=2)], FIRST))
    invalid(lambda: replay([replace(ctl, mark=UNKNOWN)], FIRST))
    invalid(lambda: replay([replace(ctl, work=0)], FIRST))
    eq(replay([bulk, ctl], FIRST)["feedback"], (40, 50, 1))
    eq(replay([bulk, replace(ctl, at=0)], FIRST)["feedback"], (0, 10, 1))
    triple = replay([bulk, ctl, view], FIRST)
    eq(triple["feedback"], (48, 58, 1))
    eq(triple, replay([view, ctl, bulk], FIRST))
    eq(triple, replay([bulk, replace(ctl, mark=4), replace(view, mark=5)], FIRST))
    eq(replay([ctl, view], FIRST)["feedback"], (9, 19, 1))
    eq(replay([ctl, view], SECOND)["feedback"], (1, 11, 1))
    eq(verdict(None, 20, 49), "VIOLATED")
    eq(verdict(None, 20, 10), "UNPROVED")
    eq(verdict(39 + 8 + 10, 57, 57), "PROVED")
    eq(verdict(57, 56, 57), "VIOLATED")
    eq(verdict(57, 56, 55), "UNPROVED")
    eq(verdict(56, 57, 57), "INCONSISTENT")
    a = replay([replace(ctl, at=0)], FIRST)["feedback"]
    b = replay([replace(ctl, at=a[1]+4), replace(bulk, work=35)], SECOND)["feedback"]
    eq(a, (0, 10, 1))
    eq(b, (35, 45, 1))
    eq(b[1] + 7 + 6, 58)
    eq(verdict(None, 50, 58), "VIOLATED")
    eq(verdict(6 + 49 + 4 + 31 + 7, 95, 80), "UNPROVED")

    grid = 0
    for residual, ahead, own in product(range(6), range(6), range(1, 9)):
        rows = [replace(ctl, work=own)]
        if residual:
            rows.append(replace(bulk, work=1+residual))
        if ahead:
            rows.append(replace(view, work=ahead))
        start, end, q = replay(rows, FIRST)["feedback"]
        assert (start-1, end-1, q) == (residual+ahead, residual+ahead+own, 1)
        grid += 1
    for n in range(1, 25):
        rows = [Card("target", 0, 1, 0, 0)]
        rows.extend(Card(f"h{i}", 3*i, 3, i+1, 5) for i in range(n))
        assert replay(rows, FIRST)["target"] == (3*n, 3*n+1, 0)
    print(f"PASS: {fixed} fixed checks, {grid} budget cases, 24 interference contrasts")


if __name__ == "__main__":
    main()
