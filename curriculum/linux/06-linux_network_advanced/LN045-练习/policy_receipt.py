"""Paper receipts only. No policy installation, I/O, interfaces, or clocks."""
from collections import Counter
from itertools import product
from typing import NamedTuple

class Ticket(NamedTuple):
    name: str
    proposer: str
    reviewer: str
    deployer: str
    observer: str
    approved: object
    staged: object
    observed: object
    count: object

TARGET=('demo',2,'digest-B')
OLD=('demo',1,'digest-A')
OTHER=('other',2,'digest-B')
CHANGED=('demo',2,'digest-C')
ROLES=('writer','review','publish','observe')

def evaluate(t):
    if tuple(t[1:5]) != ROLES:
        return 'DUTIES'
    if t.approved != TARGET:
        return 'APPROVAL'
    if t.staged != TARGET:
        return 'CANDIDATE'
    if t.observed is None:
        return 'UNKNOWN_ACTIVE'
    if t.observed != TARGET:
        return 'OTHER_ACTIVE'
    if t.count is None:
        return 'UNKNOWN_COUNT'
    if t.count != (TARGET,3,1,2):
        return 'COUNT_CONFLICT'
    return 'QUALIFIED'

BASE=Ticket('a',*ROLES,TARGET,TARGET,TARGET,(TARGET,3,1,2))
PLAN=(BASE,BASE._replace(name='b',reviewer='writer'),
      BASE._replace(name='c',approved=None),BASE._replace(name='d',staged=CHANGED),
      BASE._replace(name='e',observed=None),BASE._replace(name='f',observed=OLD,count=(OLD,3,1,2)),
      BASE._replace(name='g',count=None),BASE._replace(name='h',count=(TARGET,3,2,2)),
      BASE._replace(name='i',count=(OLD,3,1,2)), BASE._replace(name='j',observed=OTHER))

def audit(expected, rows):
    keys=[t.name for t in rows]
    return ('COVERAGE' if Counter(keys)!=Counter(expected) or len(keys)!=len(set(keys))
            else dict(Counter(evaluate(t) for t in rows)))

def independent(t):
    observations = {
      ('role', tuple(t[1:5])), ('approval',t.approved), ('package',t.staged),
      ('observed_any',t.observed is not None), ('observed',t.observed),
      ('count_any',t.count is not None), ('count',t.count)
    }
    requirements = [
        (('role', ROLES),'DUTIES'), (('approval',TARGET),'APPROVAL'),
        (('package',TARGET),'CANDIDATE'), (('observed_any',True),'UNKNOWN_ACTIVE'),
        (('observed',TARGET),'OTHER_ACTIVE'), (('count_any',True),'UNKNOWN_COUNT'),
        (('count',(TARGET,3,1,2)),'COUNT_CONFLICT')]
    missing = {name for atom,name in requirements if atom not in observations}
    return next((name for _,name in requirements if name in missing),'QUALIFIED')

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    ids=tuple(t.name for t in PLAN)
    counts=dict(QUALIFIED=1,DUTIES=1,APPROVAL=1,CANDIDATE=1,UNKNOWN_ACTIVE=1,
                OTHER_ACTIVE=2,UNKNOWN_COUNT=1,COUNT_CONFLICT=2)
    test=[('total',audit(ids,PLAN),counts),('reverse',audit(ids,PLAN[::-1]),counts),
          ('missing',audit(ids,PLAN[1:]),'COVERAGE'),
          ('duplicate',audit(ids,PLAN[:-1]+PLAN[:1]),'COVERAGE'),
          ('same-count-old',evaluate(PLAN[5]),'OTHER_ACTIVE'),
          ('same-count-wrong-generation',evaluate(PLAN[8]),'COUNT_CONFLICT'),
          ('same-generation-new-content',evaluate(PLAN[3]),'CANDIDATE'),
          ('independent-roles',evaluate(PLAN[1]),'DUTIES'),
          ('rollback-new-receipt',evaluate(BASE._replace(observed=('demo',3,'digest-A'))),'OTHER_ACTIVE')]
    for z in test: check(*z)
    n=0
    for r,a,s,o,c in product(('review','writer'),(TARGET,None,OLD),(TARGET,CHANGED),
                            (TARGET,None,OLD,OTHER),
                            ((TARGET,3,1,2),None,(OLD,3,1,2),(TARGET,3,2,2))):
        t=BASE._replace(reviewer=r,approved=a,staged=s,observed=o,count=c)
        check(t,evaluate(t),independent(t))
        n+=1
    print('LN045 synthetic policy responsibility')
    print(f'fixed={len(test)} evidence_grid={n}')
    print('planned=10 qualified=1 duties=1 approval=1 candidate=1 unknown_active=1 other_active=2 unknown_count=1 count_conflict=2')
    print('same 3/1/2 totals do not repair old activation or wrong count identity')

if __name__=='__main__': main()
