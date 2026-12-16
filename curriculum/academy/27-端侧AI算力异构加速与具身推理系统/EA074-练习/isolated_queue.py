from itertools import accumulate, product

FIXTURE = tuple(zip("ABCDEFG", (0, 1, 2, 6, 6, 11, 14), (2, 2, 1, 2, 1, 2, 1)))


def validate(cards):
    seen = set()
    last = 0
    for ident, arrival, service in cards:
        if (ident in seen or type(arrival) is not int or type(service) is not int
                or arrival < last or service <= 0):
            raise ValueError("bad paper queue")
        seen.add(ident)
        last = arrival


def schedule(cards):
    validate(cards)
    close = 0
    rows = []
    for ident, arrival, service in cards:
        start = max(arrival, close)
        close = start + service
        rows.append((ident, arrival, start, close, close - arrival))
    return rows


def grid(cards):
    validate(cards)
    i = 0
    t = 0
    remaining = 0
    rows = []
    while i < len(cards):
        ident, arrival, service = cards[i]
        if remaining == 0 and arrival <= t:
            first = t
            remaining = service
        if remaining:
            remaining -= 1
            if remaining == 0:
                rows.append((ident, arrival, first, t + 1, t + 1 - arrival))
                i += 1
        t += 1
    return rows


def raised(cards, index, extra):
    if not 0 <= index < len(cards) or type(extra) is not int or extra < 0:
        raise ValueError("bad paper change")
    return tuple((name, arrival, size + (extra if i == index else 0))
                 for i, (name, arrival, size) in enumerate(cards))


def delays(rows):
    return tuple(row[-1] for row in rows)


def differences(base, alternate):
    if [r[:2] for r in base] != [r[:2] for r in alternate]:
        raise ValueError("unpaired identities or arrival")
    return tuple(b[-1] - a[-1] for a, b in zip(base, alternate))


def residual(base, j, extra):
    owed = extra
    result = []
    for i, row in enumerate(base):
        if i < j:
            result.append(0)
        elif i == j:
            result.append(owed)
        else:
            space = max(0, row[1] - base[i - 1][3])
            owed = max(0, owed - space)
            result.append(owed)
    return tuple(result)


def quantile(values, a, b):
    if not values or not 0 < a <= b:
        raise ValueError("bad rank")
    return sorted(values)[(len(values) * a + b - 1) // b - 1]


def require(actual, want, label):
    if actual != want:
        raise RuntimeError(f"{label}: {actual!r} != {want!r}")


base = schedule(FIXTURE)
change = raised(FIXTURE, 1, 3)
alternate = schedule(change)
require(base, grid(FIXTURE), "hand grid baseline")
require(alternate, grid(change), "hand grid change")
require(delays(base), (2, 3, 3, 2, 3, 2, 1), "hand baseline")
require(delays(alternate), (2, 6, 6, 4, 5, 2, 1), "hand alternate")
delta = differences(base, alternate)
require(delta, (0, 3, 3, 2, 2, 0, 0), "hand delta")
require(delta, residual(base, 1, 3), "hand absorption")
crossed = "".join(a[0] for a, b in zip(base, alternate) if a[-1] <= 4 < b[-1])
require(crossed, "BCE", "strict crossing")
require((quantile(delays(base), 3, 4), quantile(delays(alternate), 3, 4),
         quantile(delta, 3, 4)), (3, 6, 3), "hand tails")
require(quantile((6, 5, 9), 1, 2) - quantile((1, 5, 9), 1, 2), 1, "rank change")
require(quantile((5, 0, 0), 1, 2), 0, "rank of deltas")

cases = 0
for increments in product(range(3), repeat=3):
    arrivals = tuple(accumulate((0,) + increments))
    for sizes, j, extra in product(product((1, 2), repeat=4), range(4), range(3)):
        paper = tuple(zip("ABCD", arrivals, sizes))
        changed = raised(paper, j, extra)
        original, variant = schedule(paper), schedule(changed)
        require(original, grid(paper), "grid baseline")
        require(variant, grid(changed), "grid alternate")
        require(differences(original, variant), residual(original, j, extra), "gap law")
        cases += 1

bad = [lambda: schedule((("X", 2, 1), ("Y", 1, 1))),
       lambda: schedule((("X", 0, 1), ("X", 1, 1))),
       lambda: schedule((("X", 0, 0),)),
       lambda: raised(FIXTURE, 1, -1),
       lambda: differences(base, alternate[::-1])]
for probe in bad:
    try:
        probe()
    except ValueError:
        continue
    raise RuntimeError("invalid input accepted")

print("baseline", *delays(base))
print("variant", *delays(alternate))
print("paired_delta", *delta)
print(f"sum_added={sum(delta)} strict_crossing={crossed} q75_base=3 q75_variant=6 q75_delta=3")
print(f"matrix={cases} invalid={len(bad)}")
