"""Pure interval worksheet; no packet bytes, interfaces, loaders or devices."""
from collections import Counter
from itertools import product
from typing import NamedTuple

class Case(NamedTuple):
    key: str
    start: int
    visible: int
    whole: int
    header: int
    declared: int

def decide(c):
    i, v, w, h, d = c[1:]
    if not (0 <= i <= v <= w):
        return 'BAD_EVIDENCE'
    if v-i < 2:
        return 'PREFIX_UNKNOWN'
    if not (2 <= h <= d <= w-i):
        return 'BAD_LENGTH'
    if h > v-i:
        return 'HEADER_UNKNOWN'
    if d > v-i:
        return 'HEADER_ONLY'
    return 'FULL'

def reference(c):
    i,v,w,h,d = c[1:]
    if i not in range(v+1) or v not in range(w+1):
        return 'BAD_EVIDENCE'
    seen, total = set(range(i,v)), set(range(i,w))
    prefix = {i,i+1}
    if not prefix <= seen:
        return 'PREFIX_UNKNOWN'
    H, D = set(range(i,i+h)), set(range(i,i+d))
    if not (prefix <= H <= D <= total):
        return 'BAD_LENGTH'
    if not H <= seen:
        return 'HEADER_UNKNOWN'
    return 'FULL' if D <= seen else 'HEADER_ONLY'

PLAN = tuple(Case(k,*v) for k,v in zip('abcdefghij',(
    (3,5,5,2,2), (3,4,8,2,3), (3,6,8,4,5), (3,7,8,4,5),
    (3,8,8,4,5), (3,8,9,4,3), (3,8,9,4,7), (3,9,8,2,2),
    (3,8,9,1,4), (3,8,12,2,3),
)))

def audit(ids, rows):
    names = tuple(c.key for c in rows)
    if len(set(names)) != len(names) or Counter(ids) != Counter(names):
        return 'COVERAGE'
    return dict(Counter(decide(c) for c in rows))

def check(k,a,b):
    if a != b:
        raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    ids=tuple(c.key for c in PLAN)
    counts=dict(FULL=3,PREFIX_UNKNOWN=1,HEADER_UNKNOWN=1,HEADER_ONLY=1,
                BAD_LENGTH=3,BAD_EVIDENCE=1)
    tests=[
        ('counts',audit(ids,PLAN),counts),
        ('reverse',audit(ids,PLAN[::-1]),counts),
        ('missing',audit(ids,PLAN[1:]),'COVERAGE'),
        ('duplicate',audit(ids,PLAN[:-1]+PLAN[:1]),'COVERAGE'),
        ('exact',decide(PLAN[0]),'FULL'),
        ('prefix',decide(PLAN[1]),'PREFIX_UNKNOWN'),
        ('header hidden',decide(PLAN[2]),'HEADER_UNKNOWN'),
        ('header only',decide(PLAN[3]),'HEADER_ONLY'),
        ('contradict',decide(PLAN[5]),'BAD_LENGTH'),
        ('invalid evidence',decide(PLAN[7]),'BAD_EVIDENCE'),
        ('padding',decide(PLAN[9]),'FULL')]
    for t in tests:
        check(*t)
    n=0
    for v in product(range(-1,7), repeat=5):
        c=Case('x',*v)
        check(c,decide(c),reference(c))
        n+=1
    print('LN043 synthetic interval ledger')
    print(f'fixed={len(tests)} position_grid={n}')
    print('planned=10 full=3 header_only=1 header_unknown=1 prefix_unknown=1 bad_length=3 bad_evidence=1')
    print('same start=3 whole=8 header=4 declared=5: visible 6/7/8 -> header_unknown/header_only/full')

if __name__ == '__main__':
    main()
