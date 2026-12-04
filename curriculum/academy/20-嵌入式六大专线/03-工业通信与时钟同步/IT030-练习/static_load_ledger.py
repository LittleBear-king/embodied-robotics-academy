"""Integer and rational length budgets, not frame generation or external I/O."""
from dataclasses import dataclass, replace
from fractions import Fraction
from math import lcm


@dataclass(frozen=True)
class Stream:
    label: str
    rank: int
    period: int
    carried: int
    useful: int
    jitter: int
    deadline: int


def bit_budget(carried):
    if type(carried) is not int or not 0 <= carried <= 8:
        raise ValueError("outside classical standard data-frame drawing")
    seed = 34 + 8 * carried
    base = seed + 10 + 3
    inserted = (seed - 1) // 4
    return seed, base, inserted, base + inserted


def validate(streams):
    if not streams or len({x.label for x in streams}) != len(streams):
        raise ValueError("empty or duplicate stream")
    if len({x.rank for x in streams}) != len(streams):
        raise ValueError("ambiguous rank")
    for s in streams:
        bit_budget(s.carried)
        if any(type(x) is not int for x in (s.rank, s.period, s.useful, s.jitter, s.deadline)):
            raise ValueError("noninteger classroom field")
        if not 0 < s.deadline <= s.period or not 0 <= s.jitter < s.period:
            raise ValueError("bad phase or deadline contract")
        if not 0 <= s.useful <= s.carried:
            raise ValueError("bad net content")


def ledger(streams):
    validate(streams)
    span = lcm(*(x.period for x in streams))
    rows = []
    for s in streams:
        seed, base, inserted, upper = bit_budget(s.carried)
        n = span // s.period
        rows.append((s.label, n, seed, base, inserted, upper,
                     n * 8 * s.useful, n * base, n * upper))
    totals = tuple(sum(r[i] for r in rows) for i in (1, 6, 7, 8))
    _, net, base, upper = totals
    shares = tuple(Fraction(x, span) for x in (net, base, upper))
    return span, tuple(rows), totals, shares


def deadline_check(streams, label, *, entry_qualified):
    validate(streams)
    target = next(s for s in streams if s.label == label)
    if not entry_qualified:
        return "not_in_contract", None, (), None
    higher = [s for s in streams if s.rank < target.rank]
    block = max((bit_budget(s.carried)[3] for s in streams if s.rank > target.rank), default=0)
    own = bit_budget(target.carried)[3]
    budget = target.deadline - target.jitter - own
    w = block
    history = [w]
    while w <= budget:
        newer = block + sum(((w + s.jitter) // s.period + 1) * bit_budget(s.carried)[3]
                            for s in higher)
        if newer == w:
            return "proved_for_entry", block, tuple(history), target.jitter + w + own
        w = newer
        history.append(w)
    return "not_proved_by_bound", block, tuple(history), None


def baseline():
    streams = [Stream("sync", 1, 1000, 2, 1, 5, 220)]
    for j in range(4):
        streams += [Stream(f"j{j+1}-plan", 2 + 2*j, 2000, 8, 6, 15, 360),
                    Stream(f"j{j+1}-state", 3 + 2*j, 2000, 8, 5, 20, 880),
                    Stream(f"j{j+1}-health", 11 + j, 5000, 4, 2, 30, 4000)]
    return tuple(streams)


def verify():
    s = baseline()
    span, rows, totals, shares = ledger(s)
    tighter = (replace(s[0], deadline=214),) + s[1:]
    exact = (replace(s[0], deadline=215),) + s[1:]
    swap = tuple(replace(t, rank=s[-1].rank if t == s[0] else 1)
                 if t in (s[0], s[-1]) else t for t in s)
    sparse = tuple(replace(t, period=10000) if t.label.endswith("health") else t for t in s)
    hot = tuple(replace(t, period=500, deadline=500) if t.label.endswith("health") else t for t in s)
    intermediate = tuple(replace(t, period=800, deadline=800)
                         if t.label.endswith("health") else t for t in s)
    revised_net = (replace(s[0], useful=2),) + s[1:]
    solo = (Stream("one", 1, 200, 0, 0, 0, 55),)
    checks = [
        (bit_budget(0), (34, 47, 8, 55)),
        (bit_budget(2), (50, 63, 12, 75)),
        (bit_budget(4), (66, 79, 16, 95)),
        (bit_budget(8), (98, 111, 24, 135)),
        (len(s), 13),
        (span, 10000),
        (rows[0], ("sync", 10, 50, 63, 12, 75, 80, 630, 750)),
        (rows[1], ("j1-plan", 5, 98, 111, 24, 135, 240, 555, 675)),
        (rows[2], ("j1-state", 5, 98, 111, 24, 135, 200, 555, 675)),
        (rows[3], ("j1-health", 2, 66, 79, 16, 95, 32, 158, 190)),
        (totals, (58, 1968, 5702, 6910)),
        (shares, (Fraction(1968, 10000), Fraction(5702, 10000), Fraction(691, 1000))),
        (ledger(sparse)[2], (54, 1904, 5386, 6530)),
        (ledger(hot)[3][2] > 1, True),
        (ledger(hot)[3][1] > 1, True),
        (ledger(intermediate)[3], (Fraction(33, 125), Fraction(451, 500),
                                   Fraction(109, 100))),
        (ledger(revised_net)[2], (58, 2048, 5702, 6910)),
        (deadline_check(revised_net, "sync", entry_qualified=True),
         ("proved_for_entry", 135, (135,), 215)),
        (ledger(exact), ledger(s)),
        (ledger(swap), ledger(s)),
        (deadline_check(s, "sync", entry_qualified=True), ("proved_for_entry", 135, (135,), 215)),
        (deadline_check(s, "sync", entry_qualified=False), ("not_in_contract", None, (), None)),
        (deadline_check(tighter, "sync", entry_qualified=True),
         ("not_proved_by_bound", 135, (135,), None)),
        (deadline_check(exact, "sync", entry_qualified=True),
         ("proved_for_entry", 135, (135,), 215)),
        (deadline_check(s, "j1-plan", entry_qualified=True),
         ("proved_for_entry", 135, (135, 210), 360)),
        (deadline_check(swap, "sync", entry_qualified=True)[0], "not_proved_by_bound"),
        (deadline_check(solo, "one", entry_qualified=True),
         ("proved_for_entry", 0, (0,), 55)),
        (ledger(solo)[3][0], Fraction(0)),
    ]
    for i, (got, expected) in enumerate(checks, 1):
        assert got == expected, (i, got, expected)
    malformed = (
        (), s + (s[0],),
        (replace(s[0], rank=s[1].rank),) + s[1:],
        (replace(s[0], carried=9),),
        (replace(s[0], useful=3),),
        (replace(s[0], period=0),),
        (replace(s[0], deadline=0),),
        (replace(s[0], jitter=1000),),
    )
    for m in malformed:
        try:
            ledger(m)
        except ValueError:
            pass
        else:
            raise AssertionError(m)
    print(f"PASS: {len(checks) + len(malformed)} offline checks")


def main():
    verify()
    s = baseline()
    span, rows, totals, shares = ledger(s)
    print("ideal-release window:", span, "bit slots")
    print("row: label n seed base stuffing upper net_total base_total upper_total")
    for r in rows:
        print(*r)
    print("totals (count, net, nominal, conservative):", *totals)
    print("shares (net, nominal, conservative):", *(str(x) for x in shares))
    print("single-job conditional deadlines:")
    for stream in s:
        print(stream.label, stream.deadline, deadline_check(s, stream.label, entry_qualified=True))


if __name__ == "__main__":
    main()
