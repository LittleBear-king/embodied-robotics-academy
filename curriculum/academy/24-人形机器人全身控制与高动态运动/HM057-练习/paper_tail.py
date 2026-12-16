"""Exact checks for static classroom paper cards, no external input."""
from fractions import Fraction
from itertools import combinations, product


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def paired(reference, transcription):
    keys = [key for key, value in reference]
    written = dict(transcription)
    if len(written) != len(transcription) or len(set(keys)) != len(keys):
        raise ValueError("duplicate card")
    if set(keys) != written.keys():
        raise ValueError("missing or extra card")
    return tuple(written[key] - value for key, value in reference)


def metrics(values, u, w, m, p):
    n = len(values)
    ranked = sorted(values)
    rank = (n * p.numerator + p.denominator - 1) // p.denominator
    current = longest = 0
    for value in values:
        current = current + 1 if value > u else 0
        longest = max(longest, current)
    count = sum(value > u for value in values)
    excess = sum(max(value - u, 0) for value in values)
    return (Fraction(sum(values[-w:]), w), Fraction(sum(ranked[-m:]), m),
            ranked[rank - 1], count, longest, excess)


def independent(values, u, w, m, p):
    n = len(values)
    tail = sum(Fraction(value, w) for pos, value in enumerate(values)
               if pos >= n - w)
    worst = max(sum(Fraction(values[pos], m) for pos in indices)
                for indices in combinations(range(n), m))
    quantile = min(candidate for candidate in set(values)
                   if Fraction(sum(v <= candidate for v in values), n) >= p)
    exceed = {i: v - u for i, v in enumerate(values) if v > u}
    longest = max((stop - start for start in range(n)
                   for stop in range(start + 1, n + 1)
                   if all(i in exceed for i in range(start, stop))), default=0)
    return tail, worst, quantile, len(exceed), longest, sum(exceed.values())


def main():
    reference = tuple(enumerate((10, 13, 9, 12, 8, 14, 7, 11, 16, 15)))
    written = tuple(enumerate((10, 17, 4, 12, 10, 20, 3, 12, 16, 17)))
    difference = paired(reference, written[::-1])
    require(difference == (0, 4, -5, 0, 2, 6, -4, 1, 0, 2), "paper pairs")
    values = tuple(map(abs, difference))
    p = Fraction(4, 5)
    baseline = metrics(values, 3, 2, 2, p)
    require(baseline == (1, Fraction(11, 2), 4, 4, 2, 7), "paper main")
    require(baseline == independent(values, 3, 2, 2, p), "paper independent")
    require(metrics(values, 4, 2, 2, p)[3:5] == (2, 1), "strict tie boundary")
    require(sum(v >= 4 for v in values) == 4, "inclusive tie boundary")
    changed = values[:5] + (60,) + values[6:]
    require(metrics(changed, 3, 2, 2, p)[1:3] == (Fraction(65, 2), 4),
            "changed spike")
    grouped = tuple(sorted(values))
    require(metrics(grouped, 3, 2, 2, p)[1:5] == (Fraction(11, 2), 4, 4, 4),
            "order changes longest segment")
    require(metrics((0, 2, 2), 1, 2, 2, p)[4] == 2, "unclosed terminal run")
    for invalid in (written[:-1], written[:-1] + (written[0],)):
        try:
            paired(reference, invalid)
        except ValueError:
            continue
        raise RuntimeError("accepted incomplete paper identity")

    extrema = {}
    checks = 0
    for page in product(range(4), repeat=6):
        for u in range(3):
            actual = metrics(page, u, 2, 2, p)
            require(actual == independent(page, u, 2, 2, p), (page, u))
            count, run = actual[3:5]
            key = (u, count)
            low, high = extrema.get(key, (run, run))
            extrema[key] = min(low, run), max(high, run)
            checks += 1
    for u, count in product(range(3), range(7)):
        slots = 7 - count
        require(extrema[(u, count)] == ((count + slots - 1) // slots, count),
                ("extrema", u, count))
    print("PAPER tail=1 worst=11/2 q80=4 strict_count=4 longest=2 excess=7")
    print(f"PASS checks={checks} threshold_count_groups={len(extrema)} negative_controls=7")


if __name__ == "__main__":
    main()
