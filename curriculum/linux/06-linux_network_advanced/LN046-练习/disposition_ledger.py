"""Static records, no network bytes, system observations, or actions."""
from collections import Counter
from itertools import product
from typing import NamedTuple

class Row(NamedTuple):
    name: str
    scope: str
    epoch: int
    hook: str
    later: str

TARGET = ('entry', 2)
VALUES = frozenset(('PASS','DROP','OTHER','MISSING'))
LATER = ('YES','NO','UNKNOWN')

PLAN = (
    Row('a','entry',2,'PASS','YES'), Row('b','entry',2,'PASS','NO'),
    Row('c','entry',2,'PASS','UNKNOWN'), Row('d','entry',2,'DROP','UNKNOWN'),
    Row('e','entry',2,'DROP','NO'), Row('f','entry',2,'OTHER','UNKNOWN'),
    Row('g','entry',2,'MISSING','YES'), Row('h','exit',2,'PASS','YES'),
    Row('i','entry',1,'DROP','NO'), Row('j','entry',2,'PASS','YES'),
)

def report(plan, rows):
    seen = set()
    main = Counter()
    sides = Counter()
    for r in rows:
        if r.name in seen or r.name not in plan:
            return 'COVERAGE'
        seen.add(r.name)
        if (r.scope,r.epoch)!=TARGET:
            main['OUTSIDE'] += 1
            continue
        if r.hook not in VALUES or r.later not in LATER:
            return 'INVALID'
        main[r.hook] += 1
        sides[(r.hook,r.later)] += 1
    if seen != set(plan):
        return 'COVERAGE'
    return dict(main),dict(sides)

def independent_domain(rows):
    keys = {r.name for r in rows}
    inside = {r.name for r in rows if (r.scope,r.epoch)==TARGET}
    cols = {a: {r.name for r in rows if r.hook==a} for a in VALUES}
    witness = {a: {r.name for r in rows if r.later==a} for a in LATER}
    main = {a:len(inside & ns) for a,ns in cols.items() if inside & ns}
    if keys-inside:
        main['OUTSIDE'] = len(keys-inside)
    cross = {(a,b):len(inside & ns & nr) for a,ns in cols.items()
             for b,nr in witness.items() if inside & ns & nr}
    return main,cross

def expect(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    ids=tuple(r.name for r in PLAN)
    std=({'PASS':4,'DROP':2,'OTHER':1,'MISSING':1,'OUTSIDE':2},
         {('PASS','YES'):2,('PASS','NO'):1,('PASS','UNKNOWN'):1,
          ('DROP','UNKNOWN'):1,('DROP','NO'):1,('OTHER','UNKNOWN'):1,('MISSING','YES'):1})
    altered=tuple(r._replace(later='NO') if r.name in ('a','j') else r for r in PLAN)
    second=dict(std[1]); del second[('PASS','YES')]; second[('PASS','NO')]=3
    tests=[('base',report(ids,PLAN),std),('reverse',report(ids,PLAN[::-1]),std),
           ('missing-row',report(ids,PLAN[:-1]),'COVERAGE'),
           ('repeat',report(ids,PLAN[:-1]+PLAN[:1]),'COVERAGE'),
           ('foreign-id',report(ids,PLAN+(PLAN[0]._replace(name='z'),)),'COVERAGE'),
           ('invalid-stage',report(ids,PLAN[:-1]+(PLAN[-1]._replace(hook='?'),)),'INVALID'),
           ('same-actions',report(ids,altered),(std[0],second))]
    for t in tests: expect(*t)
    options=tuple(product(('entry','exit'),(1,2),sorted(VALUES),LATER))
    grid=0
    for a,b in product(options, repeat=2):
        r=(Row('a',*a),Row('b',*b))
        expect(r,report(('a','b'),r),independent_domain(r))
        grid+=1
    print('LN046 synthetic disposition ledger')
    print(f'fixed={len(tests)} cross_grid={grid}')
    print('planned=10 scoped=8 pass=4 drop=2 other=1 missing=1 outside=2')
    print('same hook totals: PASS later yes/no/unknown 2/1/1 vs 0/3/1')
    print('missing row=COVERAGE; observed missing hook stays a separate bucket')

if __name__=='__main__': main()
