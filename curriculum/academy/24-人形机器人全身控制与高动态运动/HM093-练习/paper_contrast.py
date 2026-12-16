"""Exact synthetic paired paper-score sign distributions."""
from collections import Counter
from fractions import Fraction
from itertools import product

A_ROWS = [("皂", "a", 5), ("皂", "b", 4), ("皂", "c", 3),
          ("砂", "d", 2), ("砂", "e", 4), ("砂", "f", 5), ("砂", "j", 8),
          ("棉", "g", 3), ("棉", "h", 4), ("棉", "i", 6)]
B_ROWS = [("棉", "k", 7), ("砂", "f", 4), ("棉", "i", 6),
          ("皂", "a", 3), ("皂", "c", 3), ("砂", "d", 6),
          ("棉", "g", 5), ("棉", "h", 5), ("砂", "e", 3), ("皂", "b", 3)]


def need(ok, detail):
    if not ok:
        raise RuntimeError(detail)


def keyed(rows):
    out = {}
    for group, key, value in rows:
        if (group, key) in out:
            raise ValueError("repeated paper key")
        out[group, key] = value
    return out


def pair(a, b):
    left, right = keyed(a), keyed(b)
    return ({k: left[k] - right[k] for k in left.keys() & right.keys()},
            left.keys() - right.keys(), right.keys() - left.keys())


def enumeration(widths):
    return Counter(sum(s*w for s, w in zip(signs, widths))
                   for signs in product((-1, 1), repeat=len(widths)))


def convolution(widths):
    dist = {0: 1}
    for w in widths:
        old = dist
        dist = {}
        for t in old:
            for new in (t-w, t+w):
                dist[new] = dist.get(new, 0) + old[t]
    return dist


def verify(widths):
    ref = enumeration(widths)
    need(ref == convolution(widths), f"distribution difference {widths}")
    need(sum(ref.values()) == 2**len(widths), "direction count")
    need(all(ref[x] == ref[-x] and (x-sum(widths)) % 2 == 0 for x in ref),
         "mirror and parity")
    return ref


def main():
    p, a_only, b_only = pair(A_ROWS, B_ROWS)
    need(a_only == {("砂", "j")} and b_only == {("棉", "k")} and len(p) == 9,
         "pair coverage")
    gs = {g: [p[k] for k in sorted(p) if k[0] == g] for g in ("皂", "砂", "棉")}
    need(list(gs.values()) == [[2, 1, 0], [-4, 1, 1], [-2, -1, 0]], "paper differences")
    need([sum(x) for x in gs.values()] == [3, -2, -3], "group totals")
    groups = [verify(tuple(abs(d) for d in x if d)) for x in gs.values()]
    need(groups[0] == groups[2], "same absolute margins across paper labels")
    widths = tuple(abs(d) for d in p.values() if d)
    observed = sum(p.values())
    all_dir = verify(widths)
    two = sum(n for t, n in all_dir.items() if abs(t) >= abs(observed))
    left = sum(n for t, n in all_dir.items() if t <= observed)
    right = sum(n for t, n in all_dir.items() if t >= observed)
    need((observed, two, left, right) == (-2, 112, 56, 88), "fixed tail witnesses")
    need(two - sum(n for t, n in all_dir.items() if abs(t) > 2) == 32, "strict tail control")
    sand = groups[1]
    weighted = Fraction(sum(n for t, n in sand.items() if abs(t) >= 4), sum(sand.values()))
    unique = Fraction(sum(abs(t) >= 4 for t in sand), len(sand))
    need((weighted, unique) == (Fraction(3, 4), Fraction(2, 3)), "duplicate sums matter")
    block = verify((3, 2, 3))
    need(len(widths) == 7 and 0 not in block and sum(block.values()) == 8, "different flip unit")
    need(verify(()) == {0: 1} and enumeration(widths + (0,)) ==
         {s: 2*n for s, n in all_dir.items()}, "zero direction degeneracy")
    p2, a2, b2 = pair(A_ROWS, B_ROWS + [("砂", "j", 8)])
    need(len(p2) == 10 and not a2 and b2 == b_only and
         tuple(sorted(abs(v) for v in p2.values() if v)) == tuple(sorted(widths)),
         "true late zero changes coverage only")
    counts = 0
    for n in range(7):
        for widths in product((1, 2, 3), repeat=n):
            verify(widths)
            counts += 1
    need(counts == 1093, "finite coverage")
    print("pairs=9 unpaired=2 nonzero=7 group_sums=3,-2,-3 observed=-2")
    print(f"directions=128 inclusive_absolute={two} ({Fraction(two, 128)}) left={left} right={right}")
    print(f"finite_width_families={counts} separate_groups=3")
    print("controls=pair_keys,repeated_sums,strict_boundary,true_zero,block_unit,late_zero")
    print("offline fictional paper comparisons only")


if __name__ == "__main__":
    main()
