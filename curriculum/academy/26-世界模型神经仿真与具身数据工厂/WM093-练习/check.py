from fractions import Fraction as F
from itertools import product

# Synthetic card id, frozen split, observed red indicator, forecast A and B in quarters.
CARDS = (('d1','draft',1,4,2),('d2','draft',0,0,2),
         ('h1','holdout',1,3,2),('h2','holdout',0,3,2),
         ('h3','holdout',1,2,2),('h4','holdout',0,1,2),
         ('h5','holdout',1,4,2),('h6','holdout',0,0,2))
HOLDOUT = frozenset(('h1','h2','h3','h4','h5','h6'))

def locked(rows):
    rows = tuple(rows)
    ids = [r[0] for r in rows]
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate paper id')
    seen = set()
    result = []
    for k, part, y, a, b in rows:
        if part not in ('draft','holdout') or y not in (0,1) or any(
            type(z) is not int or z not in range(5) for z in (a,b)
        ):
            raise ValueError('bad paper record')
        if part == 'holdout':
            seen.add(k)
            result.append((y,a,b))
    if seen != HOLDOUT:
        raise ValueError('holdout membership drift')
    return result

def direct(pairs):
    return sum((F(z,4)-y)**2 for y,z in pairs)/len(pairs)

def aggregate(pairs):
    matrix = [[0,0] for _ in range(5)]
    for y,z in pairs:
        matrix[z][y] += 1
    return F(sum(k*k*n0+(4-k)**2*n1 for k,(n0,n1) in enumerate(matrix)),
             16*sum(sum(row) for row in matrix))

def need(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def reject(rows):
    try:
        locked(rows)
    except ValueError:
        return
    raise RuntimeError('invalid card accepted')

locked_rows = locked(CARDS)
for j in (1,2):
    x = [(r[0],r[j]) for r in locked_rows]
    need(direct(x) == aggregate(x), 'paper score mismatch')
    print('AB'[j-1], direct(x))
need(direct([(r[0], r[1]) for r in locked_rows]) == F(5,32), 'A fixture')
need(direct([(r[0], r[2]) for r in locked_rows]) == F(1,4), 'B fixture')
gap = direct([(r[0], r[2]) for r in locked_rows]) - direct([(r[0], r[1]) for r in locked_rows])
need(gap == F(3,32) and gap < F(1,8), "descriptive gain vs threshold")
need(direct([(0, 3)]) > direct([(0, 2)]), "not a gain on every card")
need(sorted(locked(reversed(CARDS))) == sorted(locked_rows), 'order')
reject(CARDS + (CARDS[-1],))
reject(CARDS[:-1])
reject(CARDS[:-1] + (('z','holdout',0,0,2),))
reject(CARDS[:-1] + (('h6','holdout',0,5,2),))
reject(CARDS[:-1] + (('h6','draft',0,0,2),))
tokens = tuple(product((0,1), range(5)))
n = 0
for k in (1,2,3):
    for pairs in product(tokens, repeat=k):
        need(direct(pairs) == aggregate(pairs), 'exhaustive exact mismatch')
        n += 1
print('exact comparisons:', n)
