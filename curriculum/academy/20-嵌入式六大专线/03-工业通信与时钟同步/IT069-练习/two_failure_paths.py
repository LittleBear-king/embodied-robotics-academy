from itertools import product

KEY = ("cell", 7, 4, "handoff")
RETURN_WINDOW = (5, 12)
PLAN = (14, 15)
TOL = 1


def review(edge_key, edge, sent, collector_ok, returns, count, expected=KEY):
    if edge_key != expected or edge is None or edge[0] > edge[1]:
        phase = "UNKNOWN"
    else:
        lo, hi = edge[0]-PLAN[1], edge[1]-PLAN[0]
        phase = ("WITHIN" if lo >= -TOL and hi <= TOL else
                 "SHIFT" if lo > TOL or hi < -TOL else "UNKNOWN")
    times = {t for key, t in returns if key == expected}
    inside = any(RETURN_WINDOW[0] <= t <= RETURN_WINDOW[1] for t in times)
    if sent is not True:
        path = "NOT_SENT" if sent is False and not times else "UNKNOWN"
    elif inside:
        path = "RETURNED"
    elif any(t > RETURN_WINDOW[1] for t in times):
        path = "LATE"
    else:
        path = "NO_RETURN_IN_WINDOW" if collector_ok else "UNKNOWN"
    wk = ("UNKNOWN" if path != "RETURNED" or count is None else
          "MATCH" if count == 3 else "MISMATCH")
    return phase, path, wk


def main():
    k = KEY
    old = ("cell", 6, 4, "handoff")
    next_round = ("cell", 7, 5, "handoff")
    def q(edge=(14, 15), sent=True, covered=True, returns=((k, 10),), wc=3, ek=k):
        return review(ek, edge, sent, covered, returns, wc)

    tests = [
        (q(), ("WITHIN", "RETURNED", "MATCH")),
        (q(edge=(17, 18)), ("SHIFT", "RETURNED", "MATCH")),
        (q(returns=()), ("WITHIN", "NO_RETURN_IN_WINDOW", "UNKNOWN")),
        (q(edge=(17, 18), returns=()), ("SHIFT", "NO_RETURN_IN_WINDOW", "UNKNOWN")),
        (q(edge=(17, 18), covered=False, returns=()), ("SHIFT", "UNKNOWN", "UNKNOWN")),
        (q(edge=None, returns=()), ("UNKNOWN", "NO_RETURN_IN_WINDOW", "UNKNOWN")),
        (q(edge=(15, 16)), ("UNKNOWN", "RETURNED", "MATCH")),
        (q(edge=(11, 12)), ("SHIFT", "RETURNED", "MATCH")),
        (q(edge=(16, 15)), ("UNKNOWN", "RETURNED", "MATCH")),
        (q(returns=((k, 5),)), ("WITHIN", "RETURNED", "MATCH")),
        (q(returns=((k, 12),)), ("WITHIN", "RETURNED", "MATCH")),
        (q(returns=((k, 13),)), ("WITHIN", "LATE", "UNKNOWN")),
        (q(returns=((k, 13),), covered=False), ("WITHIN", "LATE", "UNKNOWN")),
        (q(returns=((k, 4),)), ("WITHIN", "NO_RETURN_IN_WINDOW", "UNKNOWN")),
        (q(returns=((old, 10), (next_round, 11))), ("WITHIN", "NO_RETURN_IN_WINDOW", "UNKNOWN")),
        (q(returns=((k, 10),), wc=None), ("WITHIN", "RETURNED", "UNKNOWN")),
        (q(returns=((k, 10),), wc=2), ("WITHIN", "RETURNED", "MISMATCH")),
        (q(returns=((k, 10),), wc=4), ("WITHIN", "RETURNED", "MISMATCH")),
        (q(sent=False, returns=()), ("WITHIN", "NOT_SENT", "UNKNOWN")),
        (q(sent=False), ("WITHIN", "UNKNOWN", "UNKNOWN")),
        (q(sent=None, returns=()), ("WITHIN", "UNKNOWN", "UNKNOWN")),
        (q(ek=old), ("UNKNOWN", "RETURNED", "MATCH")),
        (q(covered=False), ("WITHIN", "RETURNED", "MATCH")),
        (q(returns=((k, 12), (k, 12), (old, 7))), ("WITHIN", "RETURNED", "MATCH")),
    ]
    for i, (got, want) in enumerate(tests, 1):
        if got != want:
            raise AssertionError((i, got, want))
    grid = 0
    for l, h, ok, t, wk, key in product(range(10, 20), range(10, 20), (True, False),
                                        (None, 4, 5, 10, 12, 13), (None, 2, 3, 4), (k, old)):
        values = {abs(x-y) <= TOL for x in range(l, h+1) for y in (14, 15)}
        phase = {frozenset({True}): "WITHIN", frozenset({False}): "SHIFT"}.get(
            frozenset(values), "UNKNOWN")
        possible = dict(zip((None, 4, 5, 10, 12, 13),
                            ("none", "none", "hit", "hit", "hit", "late")))
        arrival = possible[t] if key == k else "none"
        path = {"hit": "RETURNED", "late": "LATE",
                "none": "NO_RETURN_IN_WINDOW" if ok else "UNKNOWN"}[arrival]
        work = {None: "UNKNOWN", 2: "MISMATCH", 3: "MATCH", 4: "MISMATCH"}
        want = phase, path, work[wk] if arrival == "hit" else "UNKNOWN"
        got = q(edge=(l, h), covered=ok, returns=() if t is None else ((key, t),), wc=wk)
        if got != want:
            raise AssertionError((l, h, ok, t, wk, key, got, want))
        grid += 1
    print("SYNTHETIC ONLY: failure evidence ledger; no interfaces, clocks or frames")
    print(f"PASS: {len(tests)} fixed cases; {grid} independent bounded contrasts")


if __name__ == "__main__":
    main()
