"""Bounding maxima on a fictional paper ribbon, not a sensing exercise."""
from itertools import combinations, product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def envelopes(n, slope, known):
    require(n >= 1 and slope >= 0 and len(known) >= 1, "undefined-domain")
    require(all(0 <= x < n for x in known), "sample-index")
    lower = [max(y - slope * abs(x - z) for z, y in known.items()) for x in range(n)]
    upper = [min(y + slope * abs(x - z) for z, y in known.items()) for x in range(n)]
    require(all(a <= b for a, b in zip(lower, upper)), "inconsistent-samples")
    return max(lower), max(upper), lower, upper


def enumerate_ribbon(n, slope, known, pool):
    out = [max(seq) for seq in pool if all(seq[x] == y for x, y in known.items())]
    require(bool(out), "no-compatible-ribbon")
    return min(out), max(out)


def test():
    count = 0
    for n in range(1, 6):
        for slope in (0, 1):
            pool = [s for s in product(range(-n, n + 2), repeat=n)
                    if all(abs(a-b) <= slope for a, b in zip(s, s[1:]))]
            for size in range(1, n + 1):
                for cells in combinations(range(n), size):
                    for values in product((0, 1), repeat=size):
                        known = dict(zip(cells, values))
                        matches = [s for s in pool if all(s[x] == y for x, y in known.items())]
                        if not matches:
                            try:
                                envelopes(n, slope, known)
                            except ValueError as exc:
                                require(str(exc) == "inconsistent-samples", "wrong-conflict")
                            else:
                                raise RuntimeError("inconsistent sample accepted")
                            continue
                        low, high, lower, upper = envelopes(n, slope, known)
                        require((low, high) == enumerate_ribbon(n, slope, known, pool), "bound")
                        require(tuple(lower) in matches and tuple(upper) in matches, "witness")
                        count += 1
    require(envelopes(5, 1, {0: 1, 4: 1})[:2] == (1, 3), "paper-example")
    for args, reason in [((5, 1, {}), "undefined-domain"),
                         ((5, 1, {5: 0}), "sample-index"),
                         ((5, 1, {0: 0, 1: 2}), "inconsistent-samples")]:
        try:
            envelopes(*args)
        except ValueError as exc:
            require(str(exc) == reason, "negative-reason")
        else:
            raise RuntimeError("inadmissible fixture")
    print(f"fictional ribbon samples: {count}; paper example: 1; negative controls: 3")


if __name__ == "__main__":
    test()
