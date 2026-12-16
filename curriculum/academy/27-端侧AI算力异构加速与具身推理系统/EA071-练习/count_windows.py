from itertools import product

# identity, table, eligible, open, record tick, mark
FIXTURE = [
    ("A", "X", True, 2, 4, True), ("B", "X", True, 4, 5, False),
    ("C", "X", True, 5, None, None), ("D", "X", True, 5, 8, True),
    ("E", "X", True, 6, 6, True), ("F", "X", True, 7, None, None),
    ("G", "X", True, 8, 8, True), ("H", "X", False, 3, 3, True),
    ("I", "Y", True, 4, 4, True), ("J", "X", True, 0, 1, False),
]


def check(cards, lo, hi, delay, cutoff):
    if not (0 <= lo < hi and delay >= 0 and cutoff >= 0):
        raise ValueError("invalid window or cutoff")
    seen = set()
    for ident, table, eligible, opening, tick, mark in cards:
        if (ident in seen or not table or type(eligible) is not bool or opening < 0
                or (tick is None) != (mark is None)
                or (tick is not None and (tick < opening or type(mark) is not bool))):
            raise ValueError("invalid card")
        seen.add(ident)


def count(cards, table, lo, hi, delay, cutoff):
    check(cards, lo, hi, delay, cutoff)
    result = [0, 0, 0, 0, 0]  # eligible, pending, yes, no, unknown
    for _, desk, eligible, opening, tick, mark in cards:
        if desk != table or not eligible or not lo <= opening < hi:
            continue
        result[0] += 1
        due = opening + delay
        if due > cutoff:
            result[1] += 1
        elif tick is None or tick > due:
            result[4] += 1
        elif mark:
            result[2] += 1
        else:
            result[3] += 1
    return tuple(result)


def oracle(cards, table, lo, hi, delay, cutoff):
    pool = {ident for ident, desk, eligible, opening, _, _ in cards
            if desk == table and eligible and opening in range(lo, hi)}
    mature = {ident for ident, _, _, opening, _, _ in cards
              if ident in pool and opening <= cutoff - delay}
    yes, no = set(), set()
    for ident, _, _, opening, tick, mark in cards:
        if ident in mature and tick in range(opening, opening + delay + 1):
            (yes if mark else no).add(ident)
    return tuple(map(len, (pool, pool - mature, yes, no, mature - (yes | no))))


def ratio(n, d):
    return f"{n}/{d}" if d else "undefined"


def rates(values):
    eligible, pending, yes, no, unknown = values
    mature = eligible - pending
    known = yes + no
    return [ratio(mature, eligible), ratio(known, mature), ratio(yes, known),
            ratio(yes, mature), ratio(yes + unknown, mature)]


def require(actual, expected, label):
    if actual != expected:
        raise RuntimeError(f"{label}: {actual!r} != {expected!r}")


early = count(FIXTURE, "X", 2, 8, 2, 7)
late = count(FIXTURE, "X", 2, 8, 2, 9)
require(early, (6, 2, 1, 1, 2), "hand early")
require(late, (6, 0, 2, 1, 3), "hand late")
require(rates(early), ["4/6", "2/4", "1/2", "1/4", "3/4"], "hand rates")
require(rates(late), ["6/6", "3/6", "2/3", "2/6", "5/6"], "late rates")
require(rates(count([], "X", 2, 8, 2, 9)), ["undefined"] * 5, "empty")
require(rates(count(FIXTURE, "X", 2, 8, 2, 0)),
        ["0/6", "undefined", "undefined", "undefined", "undefined"], "immature")

cases = 0
for start, width, delay, cutoff, offset, mark, eligible in product(
        range(3), range(2, 5), range(3), range(6), [None, 0, 1, 3],
        [False, True], [False, True]):
    finish = start + width
    book = FIXTURE + [("K", "X", eligible, start + 1,
                      None if offset is None else start + 1 + offset,
                      None if offset is None else mark)]
    actual = count(book, "X", start, finish, delay, cutoff)
    require(actual, oracle(book, "X", start, finish, delay, cutoff), "set oracle")
    require(actual, count(book[::-1], "X", start, finish, delay, cutoff), "order")
    left = count(book, "X", start, start + 1, delay, cutoff)
    right = count(book, "X", start + 1, finish, delay, cutoff)
    require(actual, tuple(a + b for a, b in zip(left, right)), "partition")
    cases += 1

bad = [
    (FIXTURE, (3, 3, 2, 9)),
    (FIXTURE, (0, 3, -1, 9)),
    (FIXTURE, (0, 3, 1, -1)),
    (FIXTURE + FIXTURE[:1], (0, 3, 1, 9)),
    ([("Z", "X", True, 2, 1, True)], (0, 3, 1, 9)),
    ([("Z", "X", True, 2, None, False)], (0, 3, 1, 9)),
]
for cards, args in bad:
    try:
        count(cards, "X", *args)
    except ValueError:
        continue
    raise RuntimeError("invalid input accepted")

print("eligible pending yes no unknown")
print("early", *early, *rates(early))
print("late", *late, *rates(late))
print(f"matrix={cases} invalid={len(bad)}")
