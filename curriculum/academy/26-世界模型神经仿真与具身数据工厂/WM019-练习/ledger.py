"""Fictional classroom anthology slips on a bounded paper timeline."""
from fractions import Fraction
from itertools import product

H = 4
SLIPS = ("A", "B", "C")
WINDOW = tuple(range(H))


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(arrivals, marks, bands):
    need(set(arrivals) == set(SLIPS), "unknown or incomplete arrivals")
    need(all(type(t) is int and 0 <= t < H for t in arrivals.values()),
         "bad arrival")
    seen = set()
    for slip, t in marks:
        need(slip in arrivals, "unknown slip")
        need(type(t) is int and arrivals[slip] <= t < H, "bad mark time")
        need((slip, t) not in seen, "duplicate stamp identity")
        seen.add((slip, t))
    for left, right in bands:
        need(type(left) is type(right) is int and 0 <= left < right <= H,
             "bad occupied interval")


def by_sparse_events(arrivals, marks, bands):
    validate(arrivals, marks, bands)
    # First acceptance is the only numerator event.
    first = {}
    for slip, t in marks:
        first[slip] = min(t, first.get(slip, t))
    start_end = {0: 0, H: 0}
    for lo, hi in bands:
        start_end[lo] = start_end.get(lo, 0) + 1
        start_end[hi] = start_end.get(hi, 0) - 1
    depth = occupied = 0
    last = 0
    for t, delta in sorted(start_end.items()):
        if depth > 0:
            occupied += t - last
        depth += delta
        last = t
    accepted = tuple(sorted(first.items()))
    gaps = tuple(sorted(set(arrivals) - first.keys()))
    delays = tuple((slip, t - arrivals[slip]) for slip, t in accepted)
    return (accepted, gaps, len(marks), occupied, Fraction(len(first), H),
            Fraction(occupied, H), delays)


def by_dense_ticks(arrivals, marks, bands):
    validate(arrivals, marks, bands)
    accepted = []
    gaps = []
    delays = []
    for slip in SLIPS:
        i = next((t for t in WINDOW if (slip, t) in marks), None)
        if i is None:
            gaps.append(slip)
        else:
            accepted.append((slip, i))
            delays.append((slip, i - arrivals[slip]))
    busy = [i for i in WINDOW if any(a <= i < b for a, b in bands)]
    return (tuple(accepted), tuple(gaps), len(marks), len(busy),
            Fraction(len(accepted), H), Fraction(len(busy), H), tuple(delays))


def reject(arrivals, marks, bands, reason):
    for f in (by_sparse_events, by_dense_ticks):
        try:
            f(arrivals, marks, bands)
        except ValueError as e:
            need(str(e) == reason, "unexpected rejection")
        else:
            raise RuntimeError("invalid sheet accepted")


def main():
    arrivals = {"A": 0, "B": 0, "C": 1}
    marks = [("A", 1), ("A", 3), ("B", 3)]
    bands = [(0, 2), (1, 3)]
    expected = ((("A", 1), ("B", 3)), ("C",), 3, 3, Fraction(1, 2),
                Fraction(3, 4), (("A", 1), ("B", 3)))
    for f in (by_sparse_events, by_dense_ticks):
        need(f(arrivals, marks, bands) == expected, "hand evidence mismatch")
        need(f(arrivals, marks[:1], bands)[5] == Fraction(3, 4),
             "paper occupation tied to acceptances")
        need(f(arrivals, marks, [(0, 3), (3, 4)])[3] == 4, "touching bands")
        need(f(arrivals, [], bands)[4] == 0, "invented output")
        need(f(arrivals, marks, [])[5] == 0, "invented occupied ticks")
    reject(arrivals, marks + [("A", 1)], bands, "duplicate stamp identity")
    reject(arrivals, marks + [("D", 0)], bands, "unknown slip")
    reject(arrivals, marks + [("C", 0)], bands, "bad mark time")
    reject(arrivals, marks + [("A", H)], bands, "bad mark time")
    reject(arrivals, marks, bands + [(2, 2)], "bad occupied interval")
    reject({**arrivals, "C": True}, marks, bands, "bad arrival")
    possible_marks = (("A", 0), ("A", 1), ("A", 3), ("B", 1), ("B", 3),
                      ("C", 1), ("C", 3))
    possible_bands = ((0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (0, 4))
    count = 0
    for args in product((False, True), repeat=len(possible_marks) + len(possible_bands)):
        selected_marks = [m for m, on in zip(possible_marks, args) if on]
        selected_bands = [b for b, on in zip(possible_bands, args[len(possible_marks):]) if on]
        need(by_sparse_events(arrivals, selected_marks, selected_bands) ==
             by_dense_ticks(arrivals, selected_marks[::-1], selected_bands[::-1]),
             "sparse and dense ledgers disagree")
        count += 1
    print("finite_cases", count)
    print("format_or_boundary_negatives", 6)
    print("worked_checks", 5)
    print("accepted_rate", expected[4])
    print("occupied_fraction", expected[5])


if __name__ == "__main__":
    main()
