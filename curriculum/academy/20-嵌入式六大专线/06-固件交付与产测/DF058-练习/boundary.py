from collections import Counter
from fractions import Fraction
from itertools import product

def convert(t, rule):
    if type(t) is not int or rule not in ('even', 'floor', 'zero'):
        raise ValueError('invalid grid or rule')
    k, r = divmod(t, 4)
    if rule == 'even':
        k += int(r > 2 or (r == 2 and k % 2 == 1))
    elif rule == 'zero':
        k += int(t < 0 and r != 0)
    return max(-2, min(k, 2)), not -2 <= k <= 2

def aggregate(rows, rule='even'):
    bins = Counter()
    missing = saturated = 0
    for tick in rows:
        if tick is None:
            missing += 1
        else:
            code, clip = convert(tick, rule)
            bins[code] += 1
            saturated += clip
    return tuple(bins[i] for i in range(-2, 3)), missing, saturated

def check(actual, expected):
    if actual != expected:
        raise RuntimeError((actual, expected))

def main():
    check(aggregate([6,8,10,11]), ((0,0,0,0,4),0,1))
    check(aggregate([6,8,9,10]), ((0,0,0,0,4),0,0))
    check(aggregate([-11,-10,-6,None,0]), ((3,0,1,0,0),1,1))
    check(aggregate([None,0,None]), ((0,0,1,0,0),2,0))
    check(convert(-5,'floor'), (-2,False))
    check(convert(-5,'zero'), (-1,False))
    check(convert(10,'even'), (2,False))
    check(convert(11,'even'), (2,True))
    total = 0
    for a,b,c,rule in product(range(-8,8),range(-8,8),range(-8,8),('even','floor','zero')):
        seq = (a-4,b,c+5)
        scalar_round = {'even':round,'floor':Fraction.__floor__,'zero':int}[rule]
        raw = [scalar_round(Fraction(t,4)) for t in seq]
        bins = (sum(v <= -2 for v in raw),raw.count(-1),raw.count(0),raw.count(1),sum(v >= 2 for v in raw))
        check(aggregate(seq,rule),(bins,0,sum(abs(v)>2 for v in raw)))
        total += 1
    print(f'PASS fixed=8 independent={total} synthetic_only')

if __name__ == '__main__':
    main()
