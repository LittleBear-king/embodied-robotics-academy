from itertools import product
from math import gcd


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(lo, hi, r, s, a, b):
    require(lo <= hi, "range")
    require(a > 0 and b > 0, "modulus")
    require(0 <= r < a and 0 <= s < b, "residue")


def enumeration(lo, hi, r, s, a, b):
    validate(lo, hi, r, s, a, b)
    return tuple(x for x in range(lo, hi + 1) if x % a == r and x % b == s)


def arithmetic(lo, hi, r, s, a, b):
    validate(lo, hi, r, s, a, b)
    g = gcd(a, b)
    if (s - r) % g:
        return ()
    c = b // g
    t = 0 if c == 1 else (((s - r) // g) * pow(a // g, -1, c)) % c
    m = a * c
    x = r + a * t
    first = lo + ((x - lo) % m)
    return tuple(range(first, hi + 1, m))


def main():
    examples = (
        ((-4, 13, 1, 3, 4, 6), (-3, 9)),
        ((0, 8, 1, 3, 4, 6), ()),
        ((0, 16, 1, 2, 4, 6), ()),
        ((-2, 3, 0, 0, 1, 2), (-2, 0, 2)),
        ((-3, -3, 1, 3, 4, 6), (-3,)),
    )
    for args, expected in examples:
        require(arithmetic(*args) == enumeration(*args) == expected, "worked")
    count = 0
    for lo, width, a, b in product(range(-6, 5), range(9), range(1, 7), range(1, 7)):
        for r, s in product(range(a), range(b)):
            args = (lo, lo + width, r, s, a, b)
            require(enumeration(*args) == arithmetic(*args), "finite disagreement")
            count += 1
    for method in (arithmetic, enumeration):
        for args in ((2, 1, 0, 0, 1, 1), (0, 1, 0, 0, 0, 1), (0, 2, 1, 0, 1, 1)):
            try:
                method(*args)
            except ValueError:
                pass
            else:
                raise RuntimeError("malformed input accepted")
    print(f"worked={len(examples)} finite_cases={count} negatives=6 exact=1")


if __name__ == "__main__":
    main()
