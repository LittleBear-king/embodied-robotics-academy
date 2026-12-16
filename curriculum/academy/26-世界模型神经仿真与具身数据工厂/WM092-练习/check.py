from itertools import product

# Rows are fictional paper cards. The stage slots are I, C, P, V:
# identity, collection-purpose evidence, release-purpose evidence, version.
A, D, U = 'allow', 'deny', 'unknown'
STATES = (A, D, U)
CARDS = {
    'a': (A,A,A,A), 'b': (A,A,D,A), 'c': (A,U,A,A),
    'd': (A,D,U,A), 'e': (A,A,A,U), 'f': (A,A,A,D),
    'g': (U,A,A,A), 'h': (A,A,U,A), 'i': (A,A,D,U),
}

def sets(rows):
    if any(len(s) != 4 or set(s) - set(STATES) for s in rows.values()):
        raise ValueError('invalid four-column status evidence')
    columns = list(zip(*rows.values())) if rows else [()] * 4
    allowed = set(rows).intersection(*(
        {k for k, x in zip(rows, col) if x == A} for col in columns))
    denied = set().union(*(
        {k for k, x in zip(rows, col) if x == D} for col in columns))
    return allowed, denied, set(rows) - allowed - denied

def rowwalk(rows):
    result = {A: set(), D: set(), U: set()}
    for k, evidence in rows.items():
        state = A
        for cell in evidence:
            if cell == D:
                state = D
                break
            if cell == U:
                state = U
        result[state].add(k)
    return tuple(result[s] for s in STATES)

def need(test, label):
    if not test:
        raise RuntimeError(label)

universe = {i: row for i, row in enumerate(product(STATES, repeat=4))}
full = sets(universe)
need(full == rowwalk(universe), 'exhaustive agreement')
need(tuple(map(len, full)) == (1,65,15), 'closed form')
for i,row in universe.items():
    for j in range(4):
        if row[j] != U:
            continue
        for replacement in (A,D):
            updated = row[:j] + (replacement,) + row[j+1:]
            before = sets({i: row})
            after = sets({i: updated})
            need(after == rowwalk({i: updated}), 'refinement agreement')
            for k in (0,1):
                need(before[k] <= after[k], 'resolved classification regressed')
a,d,u = sets(CARDS)
need((a,d,u) == ({'a'},{'b','d','f','i'},{'c','e','g','h'}), 'fixture')
need(sets(dict(reversed(tuple(CARDS.items())))) == (a,d,u), 'order')
need(sets({}) == (set(),set(),set()), 'empty manifest')
try:
    sets({'a': (A,A,'missing column token',A)})
except ValueError:
    pass
else:
    raise RuntimeError('bad token accepted')
print('fictional allow/deny/unknown:', *(sorted(x) for x in (a,d,u)))
print('exhaustive four-column cases:', len(universe), 'sizes:', tuple(map(len,full)))
