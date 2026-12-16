from fractions import Fraction as F
from itertools import product
from math import ceil, floor


def check(name, actual, expected):
    if actual != expected:
        raise ValueError(f"{name}: {actual!r} != {expected!r}")


def rows(x_lo=2, x_hi=7):
    return tuple((x, y, 2*x+y+1, x+3*y)
                 for x, y in product(range(10), repeat=2)
                 if x+y == 9 and x_lo <= x <= x_hi)


def brute(cap_a, cap_b, x_lo=2, x_hi=7):
    return tuple(x for x, _, a, b in rows(x_lo, x_hi)
                 if a <= cap_a and b <= cap_b)


def bounds(cap_a, cap_b, x_lo=2, x_hi=7):
    low = max(x_lo, ceil((27-F(cap_b))/2))
    high = min(x_hi, floor(F(cap_a)-10))
    return tuple(range(low, high+1))


def candidates(total):
    return tuple((x, h, a+h <= 15 and b+h <= 19)
                 for x, _, a, b in rows() for h in (0, 1)
                 if a+b+2*h == total)


def main():
    actual = rows()
    check("literal rows", actual, ((2,7,12,23),(3,6,13,21),(4,5,14,19),
                                  (5,4,15,17),(6,3,16,15),(7,2,17,13)))
    check("base contract", brute(15, 19), (4, 5))
    check("strict variant", tuple(x for x, _, a, b in actual if a < 15 and b < 19), ())
    check("common cap is not both individual caps", actual[1][2]+actual[1][3] <= 34
          and actual[1][3] > 19, True)
    check("attained joint maximum", max(a+b for _, _, a, b in actual), 35)
    check("separate upper bound", max(a for _, _, a, _ in actual)
          +max(b for _, _, _, b in actual), 40)
    check("cannot change only A", brute(99, 19, 3, 6), (4, 5, 6))
    check("cannot change only B", brute(15, 99, 3, 6), (3, 4, 5))
    check("coordinatewise minimum increases", (max(a for _, _, a, _ in rows(3, 6))-15,
          max(b for _, _, _, b in rows(3, 6))-19), (1, 2))
    check("sufficient capacities", brute(16, 21, 3, 6), (3, 4, 5, 6))
    check("fractional interval has no integer", bounds(F(55,4), F(79,4)), ())
    cases = 0
    caps_a = tuple(F(i, 4) for i in range(48, 73))
    caps_b = tuple(F(j, 4) for j in range(52, 97))
    for a, b in product(caps_a, caps_b):
        check("independent enumeration vs exact bounds", brute(a, b), bounds(a, b))
        cases += 1
    joint = tuple(product((0, 1), repeat=2))
    one = tuple((u,v) for u,v in joint if u+v <= 1)
    check("shared independent stamps", all(15+u+v <= 16 and 17+u+v <= 19
                                            for u,v in joint), False)
    check("shared exclusive stamps", all(15+u+v <= 16 and 17+u+v <= 19
                                          for u,v in one), True)
    check("same-total adverse candidates", candidates(34), ((3,0,False),(5,1,False)))
    check("same-total mixed candidates", candidates(32), ((5,0,True),(7,1,False)))
    check("same-tag sums", (actual[1][2]+actual[1][3], actual[4][2]+actual[4][3]), (34, 31))
    check("mismatched tags mutation",
          (actual[1][2]+actual[4][3], actual[4][2]+actual[1][3]), (28, 37))
    by_version = tuple(brute(a,b) for a,b in ((14,19),(15,17)))
    check("each capacity version has a witness", by_version, ((4,), (5,)))
    check("no fixed witness for both versions", set(by_version[0]) & set(by_version[1]), set())
    print("HM038 offline paper-ticket arithmetic PASS")
    print(f"fixed_base_rows={len(actual)} exact_threshold_pairs={cases}")
    print("shared stamps, false pairing, candidate ambiguity, minimum changes PASS")


if __name__ == "__main__":
    main()
