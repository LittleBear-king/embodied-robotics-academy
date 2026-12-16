"""Fictional gallery evidence set cover; no equipment, external input, or attestation."""
import itertools
import json

CLAIMS = frozenset(("label", "count", "custody"))
RECORDS = (
    ("A", frozenset(("label", "count"))),
    ("B", frozenset(("count", "custody"))),
    ("C", frozenset(("custody",))),
    ("D", frozenset(("label",))),
)


def exhaustive(claims, rows):
    for size in range(len(rows) + 1):
        out = []
        for group in itertools.combinations(rows, size):
            union = frozenset().union(*(values for _, values in group))
            if claims <= union:
                out.append(tuple(name for name, _ in group))
        if out:
            return sorted(out)
    return []


def dynamic(claims, rows):
    # State: covered required claims -> all smallest prefixes so far.
    best = {frozenset(): {()}}
    for name, values in rows:
        next_best = {key: set(paths) for key, paths in best.items()}
        for key, paths in best.items():
            target = key | (values & claims)
            for path in paths:
                proposal = path + (name,)
                old = next_best.get(target)
                if old is None or len(proposal) < len(min(old)):
                    next_best[target] = {proposal}
                elif len(proposal) == len(min(old)):
                    old.add(proposal)
        best = next_best
    return sorted(best.get(claims, set()))


def main():
    cases = (
        ("ties", CLAIMS, RECORDS, [("A","B"),("A","C"),("B","D")]),
        ("missing", CLAIMS, RECORDS[:1] + RECORDS[3:], []),
        ("out_of_scope", frozenset(("network",)), RECORDS, []),
        ("empty", frozenset(), RECORDS, [()]),
        ("single", CLAIMS, RECORDS+(("Z",CLAIMS),), [("Z",)]),
    )
    out = {}
    for name, claims, rows, expected in cases:
        if exhaustive(claims, rows) != expected or dynamic(claims, rows) != expected:
            raise RuntimeError(name)
        out[name] = expected
    keys = sorted(CLAIMS)
    for rmask, qmask in itertools.product(range(16), range(8)):
        rows = tuple(r for i,r in enumerate(RECORDS) if rmask & (1 << i))
        claims = frozenset(k for i,k in enumerate(keys) if qmask & (1 << i))
        if exhaustive(claims, rows) != dynamic(claims, rows):
            raise RuntimeError((rmask, qmask))
    print(json.dumps({"cases":out,"finite_crosscheck":128}, sort_keys=True))


if __name__ == "__main__":
    main()
