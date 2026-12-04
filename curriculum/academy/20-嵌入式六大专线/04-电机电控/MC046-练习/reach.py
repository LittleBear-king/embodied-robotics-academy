from fractions import Fraction as F
from math import isqrt
from itertools import product


def judge(a, b, lo, hi, gain=F(1, 2)):
    if lo is None or hi is None:
        return 'unknown'
    if not 0 <= lo <= hi or gain <= 0:
        raise ValueError('invalid envelope')
    q = a*a + b*b
    if q <= (gain * lo)**2:
        return 'all'
    if q > (gain * hi)**2:
        return 'none'
    return 'some'


def axis_clip(a, b, v):
    r = F(v, 2)
    return tuple(max(-r, min(r, x)) for x in (a, b))


def radial_rational(a, b, v):
    # Only for integer vectors with rational magnitude in this exercise.
    q = a*a+b*b
    n = isqrt(q)
    if n*n != q:
        raise ValueError('not a rational magnitude')
    factor = min(F(1), F(v, 2*n)) if n else F(1)
    return a*factor, b*factor


def check(got, want):
    if got != want:
        raise AssertionError((got, want))


if __name__ == '__main__':
    check([judge(3, 4, v, v) for v in (8, 10, 12)],
          ['none', 'all', 'all'])
    check([judge(3, 4, *bounds) for bounds in ((8, 12), (8, 10), (10, 12), (11, None))],
          ['some', 'some', 'all', 'unknown'])
    check(axis_clip(3, 4, 8), (3, 4))
    check(radial_rational(3, 4, 8), (F(12, 5), F(16, 5)))
    check(radial_rational(0, 0, 0), (0, 0))
    check(judge(0, 0, 0, 0), 'all')
    try:
        judge(3, 4, 12, 8)
    except ValueError:
        pass
    else:
        raise AssertionError('inverted interval accepted')
    count = 0
    for a,b,lo,span in product(range(-8,9),range(-8,9),range(13),range(9)):
        hi = lo+span
        # All endpoints are integers: integer-radius feasibility can be decided
        # by the first feasible integer bus, using integer square root.
        q4 = 4*(a*a+b*b)
        root = isqrt(q4)
        need = root + (root*root < q4)
        want = 'all' if need <= lo else 'none' if need > hi else 'some'
        check(judge(a,b,lo,hi), want)
        count += 1
    print('fixed: 3/4 at bus 8,10,12 => none,all,all; projected 12/5,16/5')
    print(f'independent integer threshold comparisons: {count}')
