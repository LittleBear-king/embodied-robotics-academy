"""Paper directions and finite counters; no model, files, device or network."""
from itertools import product

COLS = ((1, 0, 1), (0, 1, 1), (1, 1, 2), (0, 0, 1))
CHOICES = (-1, 0, 1)

def must(test, detail):
    if not test:
        raise RuntimeError(detail)

def accumulate(mask):
    points = {(0, 0, 0)}
    for enabled, col in zip(mask, COLS):
        if enabled:
            points = {tuple(x+t*c for x,c in zip(p,col))
                      for p in points for t in CHOICES}
    return points

def direct(mask):
    return {tuple(sum(col[j]*t for col,t in zip(COLS,coeff))
                  for j in range(3))
            for coeff in product(*[CHOICES if yes else (0,) for yes in mask])}

def audit(before, after, locked):
    if any(k not in before or k not in after for k in locked):
        return 'UNKNOWN'
    return 'CHANGED' if any(before[k] != after[k] for k in locked) else 'SAME'

def main():
    fixed = (0,0,1)
    dense = (1,1,2)
    for mask in product((False, True), repeat=4):
        must(accumulate(mask) == direct(mask), mask)
    first = accumulate((1,1,1,0))
    last = accumulate((0,0,0,1))
    must((len(first), len(last)) == (19,3), 'point counts')
    must(fixed not in first and fixed in last, 'third correction')
    must(dense in first and dense not in last, 'coupled correction')
    must((0,0,2) not in last, 'bounded correction')
    before = {'weight':1, 'buffer':0}
    after = {'weight':1, 'buffer':1}
    must(audit(before,after,('weight',)) == 'SAME', 'parameter')
    must(audit(before,after,('weight','buffer')) == 'CHANGED', 'buffer')
    must(audit(before,{'weight':1},('weight','buffer')) == 'UNKNOWN', 'absence')
    cases=0
    for mask in product((0,1), repeat=4):
        witness = accumulate(mask)
        for p in product(range(-5,6),repeat=3):
            oracle = any(tuple(sum(t*c[j] for t,c in zip(ts,COLS))
                               for j in range(3)) == p
                         for ts in product(*[CHOICES if yes else (0,)
                                            for yes in mask]))
            must((p in witness) == oracle,(mask,p))
            cases+=1
    must(cases==21296,cases)
    print('bounded masks=16 grid-cases=21296; composed set matches direct witnesses')
    print('first-three=19 points; last-only=3 points')
    print('third-only correction: last yes, first-three no; coupled correction reverses')
    print('weight=SAME, weight+buffer=CHANGED, missing buffer=UNKNOWN')

if __name__ == '__main__':
    main()
