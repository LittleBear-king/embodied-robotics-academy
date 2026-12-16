"""Exact paper receipts. None in latent sets means unfinished, not unobserved."""
from itertools import product


def need(ok, why):
    if not ok:
        raise RuntimeError(why)


def analytical(h, a, b, closed, observed, allowed):
    if observed is None:
        candidates = {None, *(t for t in range(h+1) if not closed or t+b > h)}
    else:
        candidates = set(range(max(0, observed-b), min(h, observed-a)+1))
    return candidates & allowed


def forward(h, a, b, closed, observed, allowed):
    kept = {None} if observed is None and None in allowed else set()
    for actual, offset in product(range(h+1), range(a, b+1)):
        seen = actual + offset
        possible = {seen} if seen <= h else {None}
        if not closed:
            possible.add(None)
        if observed in possible and actual in allowed:
            kept.add(actual)
    return kept


def classes(values, cutoff):
    return {2 if t is None else int(t > cutoff) for t in values}


def direct(rows):
    return {tuple(row.count(c) for c in range(3)) for row in product(*rows)}


def recurrence(rows):
    vs = {(0, 0, 0)}
    for row in rows:
        vs = {tuple(x + (i == c) for i, x in enumerate(v)) for c in row for v in vs}
    return vs


def column_bounds(rows):
    return tuple((sum(row == {c} for row in rows), sum(c in row for row in rows))
                 for c in range(3))


def main():
    pool = set(range(9)) | {None}
    records = [(True, 4, pool), (True, 6, pool), (True, 8, pool),
               (True, None, pool), (False, None, pool), (True, 7, {4}),
               (False, None, {2}), (True, None, {None}), (True, None, {6, 7, 8})]
    cp = []
    for c, r, admissible in records:
        values = analytical(8, 1, 3, c, r, admissible)
        need(values == forward(8, 1, 3, c, r, admissible), "main time witnesses")
        need(values, "unexpected contradiction")
        cp.append(classes(values, 4))
    expect = [{0}, {0, 1}, {1}, {1, 2}, {0, 1, 2}, {0}, {0}, {2}, {1}]
    need(cp == expect, "hand category record")
    joint = direct(cp)
    need(joint == recurrence(cp) == {(3, 3, 3), (3, 4, 2), (3, 5, 1), (4, 2, 3),
                                    (4, 3, 2), (4, 4, 1), (5, 2, 2), (5, 3, 1)},
         "joint witness support")
    need(column_bounds(cp) == ((3, 5), (2, 5), (1, 3)), "hand column bounds")
    need(sum(r is not None for _, r, _ in records) == 4, "receipt count")
    need((5, 5, 3) not in joint, "extrema not simultaneous")
    need(analytical(8, 1, 3, True, 0, pool) == set(), "early impossible receipt")
    need(analytical(8, 1, 3, True, 8, {4}) == set(), "contradictory evidence")
    need(analytical(8, 1, 3, True, None, pool) == {6, 7, 8, None},
         "closed edge at H")
    need(analytical(8, 1, 3, False, None, pool) == pool,
         "open evidence retains early completion")
    need(analytical(8, 1, 3, True, 7, {4}) == {4} and
         classes({4}, 4) == {0}, "late receipt is not late completion")
    need(analytical(8, 1, 3, False, None, {2}) == {2},
         "no receipt is not noncompletion")
    cases = 0
    for h in range(6):
        domain = {None, *range(h+1)}
        for a, b in ((a, b) for a in range(4) for b in range(a, 4)):
            for c, r, witness in product((False, True), [None, *range(h+1)],
                                         (domain, {None}, {h//2})):
                got = analytical(h, a, b, c, r, witness)
                need(got == forward(h, a, b, c, r, witness),
                     f"time cases {h},{a},{b},{c},{r},{witness}")
                cases += 1
    values = [{i for i in range(3) if m & (1 << i)} for m in range(1, 8)]
    families = 0
    for n in range(5):
        for rows in product(values, repeat=n):
            ref = direct(rows)
            need(ref == recurrence(rows), "categorical support")
            projected = tuple((min(x[c] for x in ref), max(x[c] for x in ref))
                              for c in range(3))
            need(projected == column_bounds(rows), "categorical extrema")
            families += 1
    need((cases, families) == (1620, 2801), "finite coverage")
    print("paper_keys=9 receipts=4 completed=6..8 on_time=3..5 late=2..5 unfinished=1..3")
    print("joint_summaries=8")
    print(f"time_evidence_cases={cases} category_families={families}")
    print("controls=impossible_receipt,empty_conflict,closed_edge,partial_window,late_receipt,missing_receipt,separate_extrema")
    print("fictional offline paper evidence only")


if __name__ == "__main__":
    main()
