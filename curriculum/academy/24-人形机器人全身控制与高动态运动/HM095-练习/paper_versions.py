"""Exact fictional paper-card version algebra; finite, local, no real system."""
from collections import Counter
from itertools import product

STATES = tuple(product((0, 1), repeat=2))
CODES = ("00", "01", "10", "11")
HAND_V2 = dict(zip(STATES, ("10", "00", "11", "01")))
HAND_D2 = dict(zip(CODES, ((0, 1), (1, 1), (0, 0), (1, 0))))


def need(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def encode(v, x):
    r, b = x
    if v == 1:
        return f"{r}{b}"
    if v == 2:
        return f"{1-b}{r}"
    if v == 3:
        return str(r)
    raise ValueError("unknown data version")


def decode(v, w):
    if v not in (1, 2):
        raise ValueError("no full decoder for this version")
    if w not in CODES:
        raise ValueError("invalid two-symbol code")
    a, b = map(int, w)
    return (a, b) if v == 1 else (b, 1-a)


def migrate(source, target, w):
    return encode(target, decode(source, w))


def fibers(f, p):
    buckets = {}
    for code, val in zip(f, p):
        if code in buckets and buckets[code] != val:
            return False
        buckets[code] = val
    return True


def brute(f, p):
    return any(all(q[c] == y for c, y in zip(f, p))
               for q in product((0, 1), repeat=4))


def reject(fn, why):
    try:
        fn()
    except ValueError as exc:
        need(str(exc) == why, f"wrong rejection {exc}")
    else:
        raise RuntimeError("missing rejection: " + why)


def main():
    by_circle = tuple(r for r, b in STATES)
    by_frame = tuple(b for r, b in STATES)
    by_both = tuple(r*b for r, b in STATES)
    for x in STATES:
        u = encode(1, x)
        v = migrate(1, 2, u)
        need(v == HAND_V2[x], "independent mapping table")
        need(decode(1, u) == x == decode(2, v) == HAND_D2[v], "semantic preservation")
        need(migrate(2, 1, v) == u, "correct round trip")
    for code in CODES:
        need(encode(2, decode(2, code)) == code, "target code round trip")
    v3 = tuple(int(encode(3, x)) for x in STATES)
    need([fibers(v3, p) for p in (by_circle, by_frame, by_both)] == [True, False, False],
         "compression support")
    need([i for i, x in enumerate(STATES) if by_circle[i] != by_both[i]] == [2],
         "deliberate rule change")
    need(decode(1, "00") != decode(2, "00"), "identity-roundtrip false witness")
    bad = [decode(2, encode(2, (r, 1-b))) for r, b in STATES]
    need(all(x != y and x[0] == y[0] for x, y in zip(STATES, bad)),
         "circle rule masks all semantic errors")
    need(all(encode(3, (r, 0)) == str(r) for r in (0, 1))
         and (int(encode(3, (1, 1))), 0) != (1, 1), "default is not inverse")
    need(fibers((0, 0), by_both[:2]) and not fibers(v3, by_both),
         "narrow-scope false generalization")
    reject(lambda: decode(2, "1"), "invalid two-symbol code")
    reject(lambda: decode(2, "001"), "invalid two-symbol code")
    reject(lambda: decode(3, "1"), "no full decoder for this version")
    print("bijective_data_cases=4; v3_support=circle:yes,frame:no,both:no")
    counts = Counter()
    tests = possible = 0
    for f in product(range(4), repeat=4):
        counts[len(set(f))] += 1
        subtotal = 0
        for p in product((0, 1), repeat=4):
            supported = fibers(f, p)
            need(supported == brute(f, p), f"fiber vs search {f} {p}")
            tests += 1
            subtotal += supported
        need(subtotal == 2**len(set(f)), "empty-slot counting")
        possible += subtotal
    need(counts == {1: 4, 2: 84, 3: 144, 4: 24}, "image-size partition")
    need((tests, possible) == (4096, 1880), "coverage totals")
    print(f"finite_pairs={tests} factorable={possible} unfactorable={tests-possible}")
    print("controls=roundtrip_only,rule_masks_semantics,default_not_inverse,scope,bad_code,bad_rule_swap")
    print("fictional paper-data contracts only")


if __name__ == "__main__":
    main()
