"""Synthetic records only: no protocol bytes or system interactions."""
from collections import Counter
from itertools import product
from typing import NamedTuple

class Row(NamedTuple):
    name: str
    version: str
    type_code: str
    scope: str
    coverage: str
    shape: str

DICTIONARY = {('v1','K'): ('notice','single'), ('v1','L'): ('status','pair'),
              ('v2','K'): ('status','pair'), ('v2','L'): ('notice','single')}
REVIEW = {'notice': 'REVIEW', 'status': 'ARCHIVE'}

def decide(r):
    if r.scope != 'entry':
        return 'OUTSIDE', 'NO_DECISION'
    if r.coverage != 'full':
        return ('PARTIAL' if r.coverage == 'partial' else 'CONFLICT'), 'NO_DECISION'
    if r.version not in ('v1','v2'):
        return 'UNKNOWN_VERSION', 'NO_DECISION'
    classification = DICTIONARY.get((r.version, r.type_code))
    if classification is None:
        return ('LOCAL' if r.type_code == 'E' else 'UNASSIGNED'), 'NO_DECISION'
    kind, expected = classification
    return (kind, REVIEW[kind]) if r.shape == expected else ('CONFLICT','NO_DECISION')

def audit(plan, rows):
    observed = [r.name for r in rows]
    if Counter(observed) != Counter(plan) or len(observed)!=len(set(observed)):
        return 'COVERAGE'
    return dict(Counter(decide(r)[0] for r in rows))

ROWS = tuple(Row(k,*v) for k,v in zip('abcdefghijklm',(
    ('v1','K','entry','full','single'), ('v2','K','entry','full','pair'),
    ('v2','K','entry','full','single'), ('v1','L','entry','full','pair'),
    ('v2','L','entry','full','single'), ('v1','E','entry','full','single'),
    ('v1','N','entry','full','pair'), ('?','K','entry','full','single'),
    ('v2','K','entry','partial','pair'), ('v1','K','exit','full','single'),
    ('v1','K','entry','conflict','single'), ('v2','L','entry','full','pair'),
    ('v2','E','entry','partial','single')
)))

# Independent enumerated relation: all four qualifying (version, label, shape) triples.
POS = {('v1','K','single'): ('notice','REVIEW'), ('v2','L','single'): ('notice','REVIEW'),
       ('v1','L','pair'): ('status','ARCHIVE'), ('v2','K','pair'): ('status','ARCHIVE')}

def reference(v,c,s,b,h):
    ranks = {100: ('OUTSIDE','NO_DECISION'), 90: ('CONFLICT','NO_DECISION'),
             80: ('PARTIAL','NO_DECISION'), 70: ('UNKNOWN_VERSION','NO_DECISION'),
             60: ('LOCAL','NO_DECISION'), 50: ('UNASSIGNED','NO_DECISION')}
    tests = (100 if s!='entry' else 0, 90 if b=='conflict' else 0,
             80 if b=='partial' else 0, 70 if v=='?' else 0,
             {'E':60,'N':50}.get(c,0))
    n=max(tests)
    return ranks[n] if n else POS.get((v,c,h), ('CONFLICT','NO_DECISION'))

def check(label,a,b):
    if a!=b: raise SystemExit(f'{label}: {a!r} != {b!r}')

def main():
    ids=tuple(r.name for r in ROWS)
    counts={'notice':2,'status':2,'CONFLICT':3,'LOCAL':1,'UNASSIGNED':1,
            'UNKNOWN_VERSION':1,'PARTIAL':2,'OUTSIDE':1}
    tests=[('count',audit(ids,ROWS),counts),('reverse',audit(ids,ROWS[::-1]),counts),
           ('missing',audit(ids,ROWS[:-1]),'COVERAGE'),
           ('duplicate',audit(ids,ROWS[:-1]+ROWS[:1]),'COVERAGE'),
           ('v1',decide(ROWS[0]),('notice','REVIEW')),
           ('v2',decide(ROWS[1]),('status','ARCHIVE')),
           ('wrongshape',decide(ROWS[2]),('CONFLICT','NO_DECISION')),
           ('local',decide(ROWS[5]),('LOCAL','NO_DECISION')),
           ('localpartial',decide(ROWS[12]),('PARTIAL','NO_DECISION'))]
    for a,b,c in tests: check(a,b,c)
    n=0
    for v in product(('v1','v2','?'),('K','L','E','N'),('entry','exit'),
                     ('full','partial','conflict'),('single','pair','other')):
        check(v,decide(Row('x',*v)),reference(*v))
        n+=1
    print('LN044 synthetic semantic classification')
    print(f'fixed={len(tests)} relation_grid={n}')
    print('planned=13 notice=2 status=2 conflict=3 local=1 unassigned=1 unknown_version=1 partial=2 outside=1')
    print('same K: v1+single=notice; v2+pair=status; v2+single=conflict')

if __name__=='__main__': main()
