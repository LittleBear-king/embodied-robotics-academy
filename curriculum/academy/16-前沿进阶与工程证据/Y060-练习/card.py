"""Fixed classroom rows only. No model, files, network, device, or release."""
from fractions import Fraction as Q
from itertools import product

# Four A/B outcomes: success, failure, unknown. Independent possible
# completions are part of this toy data definition, not a general assumption.
ROWS = (
    ('A', 'clear', 1, 1),
    ('A', 'clear', 1, 0),
    ('A', 'clear', 1, 1),
    ('B', 'mixed', 0, 1),
    ('C', 'mixed', None, 0),
    ('D', 'mixed', 0, None),
)
PLAN = ('clear', 'mixed', 'obscured')
VALS = (0, 1, None)

def must(test, detail):
    if not test:
        raise RuntimeError(detail)

def ratio(items):
    n = len(items)
    if not n:
        return None, None
    observed = tuple(v for v in items if v is not None)
    s = sum(observed)
    return (Q(s, len(observed)) if observed else None,
            (Q(s, n), Q(s + n - len(observed), n)))

def grouped(rows, col):
    by = {}
    for row in rows:
        by.setdefault(row[0], []).append(row[col])
    if not by:
        return None
    vals = [ratio(v)[1] for v in by.values()]
    return tuple(sum(v[i] for v in vals) / len(vals) for i in (0, 1))

def diff(rows):
    if not rows:
        return None
    low = sum((0 if b is None else b) - (1 if a is None else a)
              for a, b in rows)
    high = sum((1 if b is None else b) - (0 if a is None else a)
               for a, b in rows)
    return Q(low, len(rows)), Q(high, len(rows))

def completions(values):
    for world in product((0, 1), repeat=values.count(None)):
        tail = iter(world)
        yield tuple(next(tail) if v is None else v for v in values)

def main():
    a = tuple(row[2] for row in ROWS)
    b = tuple(row[3] for row in ROWS)
    pairs = tuple(zip(a, b))
    must(ratio(a) == (Q(3, 5), (Q(1, 2), Q(2, 3))), 'A rows')
    must(ratio(b) == (Q(3, 5), (Q(1, 2), Q(2, 3))), 'B rows')
    must(grouped(ROWS, 2) == (Q(1, 4), Q(1, 2)), 'A sources')
    must(grouped(ROWS, 3) == (Q(5, 12), Q(2, 3)), 'B sources')
    must(diff(pairs) == (Q(-1, 6), Q(1, 6)), 'paired bounds')
    must(tuple(sorted({Q(sum(y)-sum(x), len(x))
                       for x in completions(a) for y in completions(b)}))
         == (Q(-1, 6), Q(0), Q(1, 6)), 'paired exact support')
    table = tuple((name, sum(row[1] == name for row in ROWS))
                  for name in PLAN)
    must(table == (('clear', 3), ('mixed', 3), ('obscured', 0)), 'slices')
    must(ratio(()) == (None, None) and ratio((None,)) == (None, (0, 1)),
         'unmeasured versus unresolved')
    counts = [0, 0, 0]
    for n in range(1, 6):
        for values in product(VALS, repeat=n):
            possible = [Q(sum(w), n) for w in completions(values)]
            must(ratio(values)[1] == (min(possible), max(possible)), values)
            counts[0] += 1
            # Sources are alternating even and odd positions; compute the
            # world oracle from position weights, not a grouping dictionary.
            rows = tuple((i % 2, '', v, v) for i, v in enumerate(values))
            weights = tuple(Q(1, (1 if n == 1 else 2) *
                              len(range(i % 2, n, 2))) for i in range(n))
            weighted = [sum(w*c for w, c in zip(weights, world))
                        for world in completions(values)]
            must(grouped(rows, 2) == (min(weighted), max(weighted)), values)
            counts[1] += 1
    for n in range(1, 5):
        for a0 in product(VALS, repeat=n):
            for b0 in product(VALS, repeat=n):
                worlds = [Q(sum(y) - sum(x), n) for x in completions(a0)
                          for y in completions(b0)]
                must(diff(tuple(zip(a0, b0))) == (min(worlds), max(worlds)),
                     (a0, b0))
                counts[2] += 1
    must(counts == [363, 363, 7380], counts)
    print('rows=6 roots=4 clear=3 mixed=3 obscured=UNMEASURED')
    print('A known=3/5 row=[1/2,2/3] source=[1/4,1/2]')
    print('B known=3/5 row=[1/2,2/3] source=[5/12,2/3]')
    print('paired B-A=[-1/6,1/6]; exact={-1/6,0,1/6}')
    print('independent worlds: rows/group/paired=363/363/7380')

if __name__ == '__main__':
    main()
