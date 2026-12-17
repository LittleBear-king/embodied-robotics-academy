"""Offline synthetic catalogue review; no external data or systems."""
from collections import Counter
from fractions import Fraction as Q
from itertools import product

OUTCOMES = (0, 1, None)

def validate(rows):
    ids = set()
    for i, stratum, a, b in rows:
        if i in ids or stratum not in ('common', 'rare'):
            raise ValueError('invalid identity or cohort')
        if any(x is not None and (type(x) is not int or x not in (0, 1))
               for x in (a, b)):
            raise ValueError('invalid score')
        ids.add(i)
    n = Counter(r[1] for r in rows)
    if set(n) != {'common', 'rare'}:
        raise ValueError('empty cohort')
    return n

def ranges(rows, macro):
    n = validate(rows)
    lo = hi = Q(0)
    for _, g, a, b in rows:
        w = Q(1, 2*n[g]) if macro else Q(1, len(rows))
        lo += w*((0 if a is None else a)-(1 if b is None else b))
        hi += w*((1 if a is None else a)-(0 if b is None else b))
    return lo, hi

def exhaustive(rows, macro):
    validate(rows)
    choices = [list(product(*[(0, 1) if x is None else (x,) for x in (a,b)]))
               for _, g, a, b in rows]
    scores = []
    for values in product(*choices):
        differences = [a-b for a,b in values]
        if macro:
            groups = [[d for (_, g, _, _), d in zip(rows, differences) if g == k]
                      for k in ('common', 'rare')]
            scores.append(sum(Q(sum(ds), len(ds)) for ds in groups)/2)
        else:
            scores.append(Q(sum(differences), len(rows)))
    return min(scores), max(scores)

def require(cond, detail):
    if not cond:
        raise RuntimeError(detail)

def main():
    groups = ('common', 'common', 'rare')
    trials = 0
    for values in product(product(OUTCOMES, repeat=2), repeat=3):
        rows = [(i, g, *ab) for i,(g,ab) in enumerate(zip(groups, values))]
        for macro in (False, True):
            require(ranges(rows, macro) == exhaustive(rows, macro), rows)
            require(ranges(rows, macro) == ranges(rows[::-1], macro), 'order')
            trials += 1
    flip = [(i, 'common', int(i < 3), 0) for i in range(4)]
    flip.append((4, 'rare', 0, 1))
    require(ranges(flip, False) == (Q(2,5),Q(2,5)), 'micro')
    require(ranges(flip, True) == (Q(-1,8),Q(-1,8)), 'macro')
    missing = [(0,'common',1,0),(1,'rare',None,1)]
    require(ranges(missing, False) == (0,Q(1,2)), 'missing')
    for bad in ([*flip, flip[0]], [(0,'common',0,0)],
                [(0,'common',True,0),(1,'rare',1,0)]):
        try:
            ranges(bad, False)
        except ValueError:
            pass
        else:
            raise RuntimeError('expected rejection')
    print('paired comparisons:', trials)
    print('micro / macro:', ranges(flip, False)[0], ranges(flip, True)[0])
    print('missing:', *ranges(missing, False))

if __name__ == '__main__':
    main()
