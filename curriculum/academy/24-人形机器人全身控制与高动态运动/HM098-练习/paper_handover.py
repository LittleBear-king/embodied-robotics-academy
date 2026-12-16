"""Fictional paper index relations; local, deterministic, no real system."""
from itertools import product


def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def register(rows, source, target):
    seen = set()
    for a, b in rows:
        if a not in source or b not in target:
            raise ValueError("outside paper universe")
        if (a, b) in seen:
            raise ValueError("duplicate paper edge")
        seen.add((a, b))
    return seen


def align(left, right):
    if left != right:
        raise ValueError("intermediate version mismatch")


def triple(p, m, c, r, s):
    cert = {(a, b, d) for a, b, d in product(p, m, c)
            if (a, b) in r and (b, d) in s}
    return {(a, d) for a, _, d in cert}, cert


def rows_join(p, m, c, r, s):
    rrows = {a: set() for a in p}
    srows = {b: set() for b in m}
    scols = {d: set() for d in c}
    for a, b in r:
        rrows[a].add(b)
    for b, d in s:
        srows[b].add(d)
        scols[d].add(b)
    ends = {(a, d) for a in p for d in set().union(*(srows[b] for b in rrows[a]))}
    proof = {(a, b, d) for a in p for d in c for b in (rrows[a] & scols[d])}
    viable_m = {b for b in m if srows[b]}
    reachable_m = set().union(*rrows.values())
    left = all(row & viable_m for row in rrows.values())
    right = all(col & reachable_m for col in scols.values())
    return ends, proof, left, right


def verify(p, m, c, r, s):
    ends, proof = triple(p, m, c, r, s)
    r_end, r_proof, left, right = rows_join(p, m, c, r, s)
    need((ends, proof) == (r_end, r_proof), f"relation disagreement {r} {s}")
    need({a for a, _ in ends} == set(p) if left else {a for a, _ in ends} != set(p),
         "left coverage via seam")
    need({d for _, d in ends} == set(c) if right else {d for _, d in ends} != set(c),
         "right coverage via seam")
    return ends, proof, left, right


def sets(edges):
    for mask in range(1 << len(edges)):
        yield {e for i, e in enumerate(edges) if mask & (1 << i)}


def reject(fn, why):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == why, f"unexpected rejection {exc}")
    else:
        raise RuntimeError("did not reject: " + why)


def main():
    p = tuple(f"p{i}" for i in range(3))
    m = tuple(f"m{i}" for i in range(4))
    c = tuple(f"c{i}" for i in range(3))
    align("paper-v1", "paper-v1")
    r = register((("p0", "m0"), ("p0", "m1"), ("p1", "m1"),
                  ("p1", "m2"), ("p2", "m3")), p, m)
    s = register((("m0", "c0"), ("m1", "c0"), ("m1", "c1"), ("m2", "c2")), m, c)
    ends, proof, left, right = verify(p, m, c, r, s)
    need(ends == {("p0", "c0"), ("p0", "c1"), ("p1", "c0"), ("p1", "c1"), ("p1", "c2")}
         and len(proof) == 6 and not left and right, "main paper answer")
    need({b for a, b, d in proof if (a, d) == ("p0", "c0")} == {"m0", "m1"},
         "main provenance")
    need(("p0", "c2") not in ends, "separate witnesses do not join")
    narrowed = verify(p, m, c, r - {("p0", "m0")}, s)
    need(narrowed[0] == ends and len(narrowed[1]) == 5 and narrowed[1] < proof,
         "same endpoints, missing provenance")
    changed = verify(p, m, c, r, (s - {("m2", "c2")}) | {("m0", "c2")})
    need(len(changed[0]) == len(ends) and changed[0] != ends, "same size, new identities")
    reject(lambda: align("paper-v1", "paper-v2"), "intermediate version mismatch")
    reject(lambda: register([("p0", "m0")]*2, p, m), "duplicate paper edge")
    reject(lambda: register([("p0", "c0")], p, m), "outside paper universe")
    count = 0
    for size in (2, 3):
        P, M, C = tuple(range(2)), tuple(range(size)), tuple(range(2))
        for R in sets(tuple(product(P, M))):
            for S in sets(tuple(product(M, C))):
                verify(P, M, C, R, S)
                count += 1
    need(count == 4352, "case count")
    print("paper_pages=3 folders=4 columns=3 endpoints=5 witnesses=6")
    print("left_covered=false missing=p2; right_covered=true; p0:c0=m0,m1")
    print(f"independent_relation_pairs={count}")
    print("controls=common_middle,hidden_provenance,identity_swap,version,duplicate,universe,coverage_direction")
    print("offline fictional paper relations only")


if __name__ == "__main__":
    main()
