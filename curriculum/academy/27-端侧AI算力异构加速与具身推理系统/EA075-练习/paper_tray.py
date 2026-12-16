from itertools import product

FIXTURE = tuple((tuple(s), n) for s, n in
                (("AB", 1), ("CDE", 0), ("FG", 1), ("H", 2),
                 ("", 3), ("IJ", 2), ("K", 1)))


def validate(capacity, steps):
    if type(capacity) is not int or capacity < 0:
        raise ValueError("bad capacity")
    seen = set()
    for offers, demand in steps:
        if type(demand) is not int or demand < 0:
            raise ValueError("bad demand")
        for ident in offers:
            if not ident or ident in seen:
                raise ValueError("bad paper identity")
            seen.add(ident)


def slices(capacity, steps, drain_first):
    validate(capacity, steps)
    queue = ()
    report = []
    for offers, demand in steps:
        if drain_first:
            take, tail = queue[:demand], queue[demand:]
            free = capacity - len(tail)
            accept, defer = offers[:free], offers[free:]
            queue = tail + accept
        else:
            free = capacity - len(queue)
            accept, defer = offers[:free], offers[free:]
            full = queue + accept
            take, queue = full[:demand], full[demand:]
        report.append((take, accept, defer, queue))
    return report


def unit_oracle(capacity, steps, drain_first):
    queue = []
    report = []
    for offers, demand in steps:
        take, accept, defer = [], [], []
        phases = ("take", "offer") if drain_first else ("offer", "take")
        for phase in phases:
            if phase == "take":
                for _ in range(demand):
                    if queue:
                        take.append(queue.pop(0))
            else:
                for ident in offers:
                    if len(queue) == capacity:
                        defer.append(ident)
                    else:
                        queue.append(ident)
                        accept.append(ident)
        report.append(tuple(tuple(v) for v in (take, accept, defer, queue)))
    return report


def require(actual, want, label):
    if actual != want:
        raise RuntimeError(f"{label}: {actual!r} != {want!r}")


def audit(capacity, steps, report):
    prior = 0
    delivered, admitted = (), ()
    for (offers, demand), (take, accept, defer, queue) in zip(steps, report):
        require(accept + defer, offers, "ordered partition")
        require(len(queue), prior + len(accept) - len(take), "stock")
        require(0 <= len(queue) <= capacity and len(take) <= demand, True, "cap")
        prior = len(queue)
        delivered += take
        admitted += accept
        require(delivered + queue, admitted, "fifo prefix")


def totals(report):
    return (*[sum(len(row[j]) for row in report) for j in (1, 2, 0)],
            len(report[-1][-1]) if report else 0)


main = slices(3, FIXTURE, True)
other = slices(3, FIXTURE, False)
encoded_main = [("", "AB", "", "AB"), ("", "C", "DE", "ABC"),
                ("A", "F", "G", "BCF"), ("BC", "H", "", "FH"),
                ("FH", "", "", ""), ("", "IJ", "", "IJ"),
                ("I", "K", "", "JK")]
encoded_other = [("A", "AB", "", "B"), ("", "CD", "E", "BCD"),
                 ("B", "", "FG", "CD"), ("CD", "H", "", "H"),
                 ("H", "", "", ""), ("IJ", "IJ", "", ""),
                 ("K", "K", "", "")]
for flag, actual, hand in [(True, main, encoded_main), (False, other, encoded_other)]:
    require(actual, [tuple(tuple(s) for s in row) for row in hand], "hand identities")
    require(actual, unit_oracle(3, FIXTURE, flag), "unit oracle fixture")
    audit(3, FIXTURE, actual)
require(totals(main), (8, 3, 6, 2), "main totals")
require(totals(other), (8, 3, 8, 0), "other totals")
require(slices(0, (), True), [], "empty")

cases = 0
for cap in range(4):
    for plan in product(product(range(3), repeat=2), repeat=3):
        steps = tuple((tuple(f"{t}:{j}" for j in range(a)), d)
                      for t, (a, d) in enumerate(plan))
        for flag in (True, False):
            rows = slices(cap, steps, flag)
            require(rows, unit_oracle(cap, steps, flag), "unit oracle matrix")
            audit(cap, steps, rows)
        cases += 1

invalid = [(-1, FIXTURE), (3, ((("A",), -1),)),
           (3, ((("A", "A"), 1),)), (3, ((("",), 0),))]
for cap, steps in invalid:
    try:
        slices(cap, steps, True)
    except ValueError:
        continue
    raise RuntimeError("invalid paper input accepted")

for i, row in enumerate(main):
    print(i, *("".join(x) or "-" for x in row))
print("totals accepted deferred taken left")
print("drain_first", *totals(main))
print("offer_first", *totals(other))
print(f"matrix={cases} policy_checks={2 * cases} invalid={len(invalid)}")
