"""Analyze finite cycles in fictional reading cards, not a controller."""
from itertools import product


def require(ok, why):
    if not ok:
        raise ValueError(why)


def check(table, start):
    n = len(table)
    require(n > 0, "empty-cards")
    require(0 <= start < n, "start")
    require(all(0 <= row < n for row in table), "unlisted-card")


def seen_method(table, start):
    check(table, start)
    visited = {}
    p = start
    while p not in visited:
        visited[p] = len(visited)
        p = table[p]
    return visited[p], len(visited) - visited[p], p


def two_walkers(table, start):
    check(table, start)
    slow, fast = table[start], table[table[start]]
    while slow != fast:
        slow, fast = table[slow], table[table[fast]]
    lead = start
    mu = 0
    while lead != slow:
        lead, slow = table[lead], table[slow]
        mu += 1
    tail = table[lead]
    period = 1
    while tail != lead:
        tail = table[tail]
        period += 1
    return mu, period, lead


def test():
    count = 0
    for n in range(1, 5):
        for table in product(range(n), repeat=n):
            for start in range(n):
                require(seen_method(table, start) == two_walkers(table, start), "disagreement")
                count += 1
    require(seen_method((1, 2, 1, 3), 0) == (1, 2, 1), "lead-in")
    require(seen_method((1, 2, 1, 3), 3) == (0, 1, 3), "fixed")
    for src, start, why in (((), 0, "empty-cards"), ((0,), 1, "start"), ((2, 0), 0, "unlisted-card")):
        try:
            seen_method(src, start)
        except ValueError as exc:
            require(str(exc) == why, "wrong-error")
        else:
            raise RuntimeError("inadmissible classroom input")
    print(f"fictional card threads: {count}; worked contrasts: 2; negative cases: 3")


if __name__ == "__main__":
    test()
