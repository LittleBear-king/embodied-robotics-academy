"""Exact support of synthetic paper-check evidence, using standard library."""
from fractions import Fraction
from itertools import product


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def support(states, weights):
    fixed = sum(w for s, w in zip(states, weights) if s == "F")
    values = {fixed}
    for s, w in zip(states, weights):
        if s == "?":
            values |= {old + w for old in values}
    return values


def completions(states):
    choices = {"F": (1,), "P": (0,), "?": (0, 1)}
    return product(*(choices[s] for s in states))


def oracle(states, weights):
    counts, scores = set(), set()
    for bits in completions(states):
        counts.add(sum(bits))
        scores.add(sum(x*y for x, y in zip(bits, weights)))
    return counts, scores


def threshold(values, q):
    return "all" if max(values) <= q else ("none" if min(values) > q else "mixed")


def ratio(n, d):
    if not d:
        raise ValueError("empty denominator")
    return Fraction(n, d)


def keyed(rows):
    out = {}
    for key, value in rows:
        if key in out:
            raise ValueError("repeated paper key")
        if value not in ("F", "P", "?"):
            raise ValueError("invalid evidence state")
        out[key] = value
    return out


def reject(fn, expected):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == expected, f"unexpected failure {exc}")
    else:
        raise RuntimeError(f"missing rejection: {expected}")


def verify(states, weights):
    f = states.count("F")
    q = states.count("?")
    counts, scores = oracle(states, weights)
    require(counts == set(range(f, f+q+1)), "failure count support")
    require(scores == support(states, weights), "weighted support")
    base = sum(w for s, w in zip(states, weights) if s == "F")
    limit = base + sum(w for s, w in zip(states, weights) if s == "?")
    require((min(scores), max(scores)) == (base, limit), "weighted endpoints")
    for v in (f-1, f, f+q-1, f+q):
        decisions = [k <= v for k in counts]
        expected = "all" if all(decisions) else ("mixed" if any(decisions) else "none")
        require(threshold(counts, v) == expected, "threshold quantifier")
    for i, s in enumerate(states):
        if s == "?":
            for new in "PF":
                child = states[:i] + (new,) + states[i+1:]
                want = support(child, weights)
                require(want <= scores, "new evidence enlarged support")
                require((min(want), max(want)) ==
                        ((base, limit-weights[i]) if new == "P" else
                         (base+weights[i], limit)), "fixed-bit endpoints")
    return counts, scores


def main():
    rows = list(zip("abcdefghijkl", "PPFPPPPF????"))
    states = tuple(keyed(rows).values())
    weights = (1,)*8 + (2, 3, 5, 0)
    counts, scores = verify(states, weights)
    require({k for k, s in rows if s == "F"} == {"c", "h"}, "known failure IDs")
    require(counts == {2, 3, 4, 5, 6} and scores == {2, 4, 5, 7, 9, 10, 12},
            "fixed paper answer")
    require([threshold(counts, q) for q in (1, 2, 5, 6)] ==
            ["none", "mixed", "mixed", "all"], "fixed threshold cases")
    require(ratio(2, 8) == Fraction(1, 4) and ratio(2, 12) == Fraction(1, 6)
            and ratio(6, 12) == Fraction(1, 2), "ratio meanings")
    require(min(counts) != max(counts) and 8 not in scores, "fill and convexification controls")
    require(not max(counts) < 6 and threshold(counts, 6) == "all", "strict comparator")
    reject(lambda: keyed(rows[:-1] + [rows[2]]), "repeated paper key")
    reject(lambda: keyed([("a", "0")]), "invalid evidence state")
    reject(lambda: ratio(0, 0), "empty denominator")
    patterns = cases = 0
    for n in range(6):
        for state in product("PF?", repeat=n):
            patterns += 1
            for w in ((1,)*n, tuple(i % 3 for i in range(n)), tuple(range(n, 0, -1))):
                verify(state, w)
                cases += 1
    require((patterns, cases) == (364, 1092), "coverage")
    print("paper_roster=12 known_pass=6 known_fail=2 unknown=4 count_min=2 count_max=6")
    print("weighted_support=2,4,5,7,9,10,12; 8_unreachable=yes")
    print("thresholds 1/2/5/6=none/mixed/mixed/all")
    print(f"evidence_patterns={patterns} weighted_cases={cases}")
    print("controls=unresolved_fills,integer_hole,strict_threshold,duplicate,state,empty_denominator")
    print("fictional paper evidence only")


if __name__ == "__main__":
    main()
