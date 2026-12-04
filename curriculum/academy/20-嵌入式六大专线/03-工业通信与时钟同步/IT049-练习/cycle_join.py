from dataclasses import dataclass, replace
from itertools import product

Key = tuple[str, int, int]
Stamp = tuple[int, int] | None


@dataclass(frozen=True)
class Attempt:
    name: str
    sent: int
    limit: int
    covered: bool
    carries: tuple[Key, ...]


@dataclass(frozen=True)
class Received:
    name: str
    at: Stamp


@dataclass(frozen=True)
class Need:
    consumer: str
    cycle: Key
    start: int
    end: int
    covered: bool = True
    required: bool = True


@dataclass(frozen=True)
class Adopt:
    consumer: str
    window: Key
    sample: Key
    at: Stamp
    mode: str = "fresh"
    qualified: bool = True


def relative(at, start, end):
    if start > end:
        raise ValueError("reversed window")
    if at is None:
        return "UNCERTAIN"
    lo, hi = at
    if lo > hi:
        raise ValueError("reversed timestamp")
    if hi < start:
        return "EARLY"
    if lo > end:
        return "LATE"
    if start <= lo and hi <= end:
        return "IN"
    return "UNCERTAIN"


def frame_result(frame, receipts):
    states = {relative(r.at, frame.sent, frame.sent + frame.limit)
              for r in receipts if r.name == frame.name}
    if "EARLY" in states:
        return "TIMING_CONFLICT"
    if "IN" in states:
        return "SEEN_IN_TIME"
    if "UNCERTAIN" in states or not frame.covered:
        return "UNKNOWN"
    return "SEEN_LATE" if "LATE" in states else "UNSEEN_BY_LIMIT"


def cycle_result(need, adoptions):
    if not need.required:
        return "NOT_REQUIRED", False
    matched = [a for a in adoptions if a.consumer == need.consumer
               and a.window == need.cycle and a.qualified]
    states = {relative(a.at, need.start, need.end) for a in matched
              if a.mode == "fresh" and a.sample == need.cycle}
    held = any(relative(a.at, need.start, need.end) == "IN"
               for a in matched if a.mode == "hold" and
               a.sample[:2] == need.cycle[:2] and a.sample[2] < need.cycle[2])
    if "IN" in states:
        return "FRESH", held
    if "UNCERTAIN" in states or not need.covered:
        return "UNKNOWN", held
    if "LATE" in states:
        return "LATE", held
    return ("HELD" if held else "NO_FRESH"), held


def index_unique(rows, key):
    result = {}
    for row in rows:
        k = key(row)
        if k in result:
            raise ValueError("duplicate key")
        result[k] = row
    return result


def audit(attempts, receipts, needs, adoptions):
    tx = index_unique(attempts, lambda f: f.name)
    expected = index_unique(needs, lambda n: (n.consumer, n.cycle))
    if any(f.limit < 0 for f in attempts) or any(n.start > n.end for n in needs):
        raise ValueError("invalid window")
    if any(e.at is not None and e.at[0] > e.at[1] for e in (*receipts, *adoptions)):
        raise ValueError("reversed timestamp")
    return ({k: frame_result(f, receipts) for k, f in tx.items()},
            {k: cycle_result(n, adoptions) for k, n in expected.items()},
            sum(r.name not in tx for r in receipts),
            sum((a.consumer, a.window) not in expected for a in adoptions))


def main():
    fixed = 0
    def eq(got, want):
        nonlocal fixed
        assert got == want, (got, want)
        fixed += 1

    def invalid(fn):
        nonlocal fixed
        try:
            fn()
        except ValueError:
            fixed += 1
        else:
            raise AssertionError("missing rejection")

    def k(n, epoch=1):
        return "state", epoch, n

    tx = [
        Attempt("a", 1, 5, True, (k(1),)),
        Attempt("b", 1, 5, True, (k(1),)),
        Attempt("c", 12, 9, True, (k(2),)),
        Attempt("d", 21, 6, True, (k(3), k(4))),
        Attempt("e", 42, 6, False, (k(5),)),
        Attempt("f", 52, 6, True, (k(6),)),
    ]
    rx = [Received("b", (5, 5)), Received("b", (6, 6)),
          Received("c", (19, 19)), Received("d", (27, 27)),
          Received("f", (58, 59)), Received("orphan", (2, 2))]
    needs = [Need("control", k(i), 10*(i-1), 10*(i-1)+7) for i in range(1, 8)]
    needs[4] = replace(needs[4], covered=False)
    needs[6] = replace(needs[6], required=False)
    needs.extend((Need("archive", k(2), 10, 25), Need("control", k(0, 2), 70, 77)))
    uses = [
        Adopt("control", k(1), k(1), (7, 7)),
        Adopt("control", k(2), k(1), (17, 17), "hold"),
        Adopt("control", k(2), k(2), (20, 20)),
        Adopt("archive", k(2), k(2), (20, 20)),
        Adopt("control", k(3), k(3), (27, 27)),
        Adopt("control", k(4), k(3), (36, 36), "hold"),
        Adopt("control", k(5), k(5), (47, 47), qualified=False),
        Adopt("control", k(6), k(6), (57, 58)),
        Adopt("control", k(0, 2), k(0, 1), (75, 75)),
        Adopt("control", k(0, 2), k(0, 2), (76, 77)),
        Adopt("unknown", k(2), k(2), (16, 16)),
    ]
    frames, cycles, orphan_rx, orphan_use = audit(tx, rx, needs, uses)
    eq(frames, {"a":"UNSEEN_BY_LIMIT", "b":"SEEN_IN_TIME", "c":"SEEN_IN_TIME",
                "d":"SEEN_IN_TIME", "e":"UNKNOWN", "f":"UNKNOWN"})
    eq([cycles["control", k(i)] for i in range(1,8)],
       [("FRESH", False), ("LATE", True), ("FRESH", False), ("HELD", True),
        ("UNKNOWN", False), ("UNKNOWN", False), ("NOT_REQUIRED", False)])
    eq(cycles["archive", k(2)], ("FRESH", False))
    eq(cycles["control", k(0, 2)], ("FRESH", False))
    eq((orphan_rx, orphan_use), (1, 1))
    eq(sum(len(f.carries) for f in tx), 7)
    eq(len(frames), 6)
    eq(audit(tx[::-1], rx[::-1], needs[::-1], uses[::-1]),
       (frames, cycles, orphan_rx, orphan_use))
    eq(frame_result(tx[0], [Received("a", (7, 7))]), "SEEN_LATE")
    eq(frame_result(tx[0], [Received("a", None)]), "UNKNOWN")
    eq(frame_result(tx[0], [Received("a", (0, 0))]), "TIMING_CONFLICT")
    eq(cycle_result(needs[1], [uses[1]]), ("HELD", True))
    eq(cycle_result(replace(needs[1], covered=False), [uses[1], uses[2]]), ("UNKNOWN", True))
    eq(cycle_result(needs[2], [replace(uses[4], at=(18,19))]), ("NO_FRESH", False))
    eq(cycle_result(needs[-1], [uses[8]]), ("NO_FRESH", False))
    eq(cycle_result(needs[2], [replace(uses[4], at=None)]), ("UNKNOWN", False))
    eq(cycle_result(replace(needs[2], covered=False), [uses[4]]), ("FRESH", False))
    eq(cycle_result(needs[2], [uses[4], uses[4]]), ("FRESH", False))
    eq(relative((18,20),20,27), "UNCERTAIN")
    eq(relative((20,27),20,27), "IN")
    invalid(lambda: audit(tx+[tx[0]], rx, needs, uses))
    invalid(lambda: audit(tx, rx, needs+[needs[0]], uses))
    invalid(lambda: audit(tx, rx+[Received("orphan", (6,4))], needs, uses))
    invalid(lambda: audit(tx, rx, [replace(needs[0], start=8)], uses))

    checks = 0
    for lo, hi, covered, qualifies, correct in product(range(9), range(9), (False, True),
                                                       (False, True), (False, True)):
        if lo > hi:
            continue
        need = replace(needs[0], start=2, end=6, covered=covered)
        use = replace(uses[0], at=(lo,hi), qualified=qualifies,
                      sample=k(1) if correct else k(1, 0))
        actual = cycle_result(need, [use])[0]
        times = set(range(lo, hi+1))
        allowed = set(range(2,7))
        if qualifies and correct and times <= allowed:
            expected = "FRESH"
        elif not covered or (qualifies and correct and times & allowed):
            expected = "UNKNOWN"
        elif qualifies and correct and lo > 6:
            expected = "LATE"
        else:
            expected = "NO_FRESH"
        assert actual == expected, (actual, expected)
        checks += 1
    print(f"PASS: {fixed} fixed checks, {checks} window and identity contrasts")


if __name__ == "__main__":
    main()
