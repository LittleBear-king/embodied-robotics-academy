STOCK = {"star": (0, 0, 3), "leaf": (0, 5)}
REQUESTS = (
    ("A", "star", 1), ("B", "star", 2), ("C", "star", 2),
    ("D", "leaf", 4), ("E", "leaf", 5),
)

def feasible(stock, requests):
    groups = {}
    ids = set()
    for name, kind, deadline in requests:
        if name in ids or kind not in stock:
            raise ValueError("invalid request")
        ids.add(name)
        groups.setdefault(kind, []).append(deadline)
    return all(len(stock[k]) >= len(dates)
               and all(t <= d for t, d in zip(sorted(stock[k]), sorted(dates)))
               for k, dates in groups.items())

def prefix(stock, requests, k, t):
    return sum(a <= t for a in stock[k]) - sum(kind == k and d <= t for _, kind, d in requests)

def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")
    print(f"{label}: {actual}")

check("equal-total-not-enough", sum(map(len, STOCK.values())) == len(REQUESTS), True)
check("star-gap-at-2", prefix(STOCK, REQUESTS, "star", 2), -1)
check("leaf-at-4", prefix(STOCK, REQUESTS, "leaf", 4), 0)
check("original", feasible(STOCK, REQUESTS), False)
check("advance-certain-arrival", feasible(STOCK | {"star": (0,0,2)}, REQUESTS), True)
check("more-wrong-kind", feasible(STOCK | {"leaf": (0,0,0,5)}, REQUESTS), False)
check("unknown-arrival-not-guaranteed", all(feasible(STOCK | {"star": (0,0,t)}, REQUESTS) for t in (2,3)), False)
check("boundary-counted", prefix(STOCK | {"star": (0,0,2)}, REQUESTS, "star", 2), 0)
check("no-requests", feasible(STOCK, ()), True)
try:
    feasible(STOCK, REQUESTS + (REQUESTS[0],))
except ValueError:
    print("duplicate request rejected")
else:
    raise RuntimeError("duplicate request accepted")
