"""DH076: exact compatible completions of fictional paper cards."""
from collections import Counter
from fractions import Fraction as F
from itertools import product
from math import comb
import numpy as np


def check(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def capacity(g, b):
    p, q, r, s, u, v = g
    n = sum(g)
    k = b - p - q
    if not 0 <= k <= u + v:
        return "contradiction", {}
    if b == 0 or b == n:
        return "undefined", {}
    result = {
        F(p + x, b) - F(r + u - x, n - b): comb(u, x) * comb(v, k-x)
        for x in range(max(0, k-v), min(u, k) + 1)
    }
    check(sum(result.values()) == comb(u+v, k), "capacity counts")
    return "defined", result


def by_card(g, b):
    p, q, r, s, u, v = g
    # Code 1 = square, code 0 = round; rows are indexed paper identities.
    known_a = [1]*p + [0]*q
    known_b = [1]*r + [0]*s
    unknown = [1]*u + [0]*v
    n = sum(g)
    result = Counter()
    found = False
    for choices in product((False, True), repeat=len(unknown)):
        groups_a = known_a + [mark for mark, a in zip(unknown, choices) if a]
        if len(groups_a) != b:
            continue
        found = True
        groups_b = known_b + [mark for mark, a in zip(unknown, choices) if not a]
        if not groups_a or not groups_b:
            continue
        aa = np.bincount(groups_a, minlength=2)
        bb = np.bincount(groups_b, minlength=2)
        d = F(int(aa[1]), int(aa.sum())) - F(int(bb[1]), int(bb.sum()))
        result[d] += 1
    if not found:
        return "contradiction", {}
    if b == 0 or b == n:
        return "undefined", {}
    return "defined", dict(result)


def reveal(g, b):
    p, q, r, s, u, v = g
    return (
        capacity((p+1, q, r, s, u-1, v), b),
        capacity((p, q, r+1, s, u-1, v), b),
    )


def main():
    a, b = (2,2,1,2,3,2), (1,1,1,1,3,2)
    sa, sb = capacity(a, 6)[1], capacity(b, 4)[1]
    check(sa == {F(-1,3):1, F(0):6, F(1,3):3}, "paper witness A")
    check(sb == {F(-11,20):1, F(-1,10):6, F(7,20):3}, "paper witness B")
    check(min(sb) < 0 < max(sb) and 0 not in sb, "not a tie")
    check(F(2,4) - F(1,3) > 0 and min(sa) < 0, "visible sign reversal")
    check(capacity(a, 1)[0] == "contradiction", "conflict")
    check(capacity((0,0,1,4,2,1), 0)[0] == "undefined", "zero denominator")
    check(set(reveal(a,6)[0][1]) == {F(0), F(1,3)}, "blue square witness")
    check(set(reveal(a,6)[1][1]) == set(sa), "orange square no reduction")
    ncases = ndefined = children = 0
    for g in product(range(3), repeat=6):
        p,q,r,s,u,v = g
        n = sum(g)
        for blue in range(-1, n+2):
            one = capacity(g, blue)
            check(one == by_card(g, blue), ("independent comparison",g,blue))
            translated = capacity((r,s,p,q,u,v), n-blue)
            check(translated == (one[0], {-x:y for x,y in one[1].items()}),
                  "colour reversal")
            ncases += 1
            if one[0] != "defined":
                continue
            ndefined += 1
            if u:
                parent = one[1]
                united = Counter()
                for status, witnesses in reveal(g, blue):
                    if status == "defined":
                        check(witnesses.keys() <= parent.keys(), "subset after reveal")
                        united.update(witnesses)
                    children += 1
                check(dict(united) == parent, "revealed identity partitions completions")
    print(f"paper-only cases={ncases} defined={ndefined} reveal_branches={children} named=8")
    print("A:", " ".join(f"{x}:{sa[x]}" for x in sorted(sa)))
    print("B:", " ".join(f"{x}:{sb[x]}" for x in sorted(sb)))


if __name__ == "__main__":
    main()
