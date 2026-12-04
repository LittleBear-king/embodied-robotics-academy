"""Paper desk closure; no endpoint, clocks, device, or physical control."""
from itertools import product

ENTRIES = tuple(product((False, True), (0, 1, 2), (False, True)))

def calculate(rows, cap=2, stride=2):
    credit = cap
    closed_at = None
    result = []
    for i, (close_request, notes, room) in enumerate(rows):
        if close_request and closed_at is None:
            closed_at = i
        if i and i % stride == 0:
            credit = min(cap, credit + 1)
        admitted = min(notes, credit)
        credit -= admitted
        result.append((admitted if room else 0, admitted if not room else 0,
                       notes - admitted, credit))
    return closed_at, result

def reference(rows, cap=2, stride=2):
    close_indexes = [i for i, row in enumerate(rows) if row[0]]
    outcome = []
    tokens = [object() for _ in range(cap)]
    for i, (_, notes, room) in enumerate(rows):
        if i in range(stride, len(rows), stride) and len(tokens) < cap:
            tokens.append(object())
        events = []
        for _ in range(notes):
            if not tokens:
                events.append("limited")
            else:
                tokens.pop()
                events.append("print" if room else "sink_miss")
        outcome.append(tuple(events.count(k) for k in
                             ("print", "sink_miss", "limited")) + (len(tokens),))
    return min(close_indexes, default=None), outcome

def need(flag, evidence):
    if not flag:
        raise ValueError(evidence)

def main():
    fixtures = [
        ((), (None, [])),
        (((True, 2, False),), (0, [(0,2,0,0)])),
        (((False, 2, True), (True, 2, True)),
         (1, [(2,0,0,0), (0,0,2,0)])),
        (((False, 0, True), (True, 0, False)), (1, [(0,0,0,2), (0,0,0,2)])),
        (((False, 2, True), (False, 0, False), (True, 2, False), (True, 1, True)),
         (2, [(2,0,0,0), (0,0,0,0), (0,1,1,0), (0,0,1,0)])),
        (((True, 0, False), (True, 0, True), (False, 1, True)),
         (0, [(0,0,0,2), (0,0,0,2), (1,0,0,1)])),
    ]
    for rows, answer in fixtures:
        need(calculate(rows) == reference(rows) == answer, ("anchor",rows))
    nc = 0
    for length in range(5):
        for rows in product(ENTRIES, repeat=length):
            for cap, stride in product(range(4), range(1, 4)):
                got = calculate(rows, cap, stride)
                need(got == reference(rows, cap, stride), ("oracle",rows,cap,stride))
                erased = tuple((row[0], 0, False) for row in rows)
                need(got[0] == calculate(erased, cap, stride)[0], ("projection",rows))
                for (_, offered, _), (published, missed, limited, credit) in zip(rows, got[1]):
                    need(published + missed + limited == offered and 0 <= credit <= cap,
                         ("ledger",rows,cap,stride))
                nc += 1
    print("anchors=%d cases=%d projected=equal" % (len(fixtures), nc))
    print("counterexample:", calculate(fixtures[4][0]))
if __name__ == "__main__":
    main()
