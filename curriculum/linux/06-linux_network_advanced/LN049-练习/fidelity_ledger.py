"""Paper records only; no rollback, actual objects, network bytes or clock."""
from collections import Counter
from itertools import product
from typing import NamedTuple

class Row(NamedTuple):
    name: str
    actual: str
    generation: int
    outcome: str
    witness: str
    baseline: str
    authorized: bool

# A new fallback generation intentionally reuses old content.
TARGET=('legacy',3)
BASE=Row('a','legacy',3,'same','same','fresh',True)
PLAN=(
    BASE,
    BASE._replace(name='b',witness='missing'),
    BASE._replace(name='c',witness='changed'),
    BASE._replace(name='d',actual='unknown'),
    BASE._replace(name='e',generation=1),
    BASE._replace(name='f',outcome='different'),
    BASE._replace(name='g',outcome='unknown'),
    BASE._replace(name='h',baseline='stale'),
    BASE._replace(name='i',authorized=False),
    BASE._replace(name='j',witness='missing',baseline='stale'),
)

def decide(r, audience):
    if not r.authorized:
        return 'BLOCKED'
    if r.actual=='unknown':
        return 'STATE_UNKNOWN'
    if (r.actual,r.generation)!=TARGET:
        return 'OTHER_STATE'
    if r.outcome=='unknown':
        return 'OUTCOME_UNKNOWN'
    if r.outcome!='same':
        return 'OUTCOME_DIFF'
    if audience=='service':
        return 'SERVICE_EQ'
    if r.witness!='same':
        return 'EVIDENCE_UNKNOWN' if r.witness=='missing' else 'EVIDENCE_DIFF'
    if r.baseline!='fresh':
        return 'NEEDS_BASELINE'
    return 'AUDIT_EQ'

def audit(ids,rows,aud):
    names=[r.name for r in rows]
    if len(set(names))!=len(names) or Counter(ids)!=Counter(names):
        return 'COVERAGE'
    return dict(Counter(decide(r,aud) for r in rows))

def ref(r,aud):
    priorities = [(r.authorized,'BLOCKED'),
        (r.actual!='unknown','STATE_UNKNOWN'),
        ((r.actual,r.generation) in {TARGET},'OTHER_STATE'),
        (r.outcome!='unknown','OUTCOME_UNKNOWN'),(r.outcome=='same','OUTCOME_DIFF')]
    if aud=='audit':
        priorities += [(r.witness!='missing','EVIDENCE_UNKNOWN'),
                       (r.witness=='same','EVIDENCE_DIFF'),(r.baseline=='fresh','NEEDS_BASELINE')]
    ranks={i: label for i,(has,label) in enumerate(priorities) if not has}
    return ranks[min(ranks)] if ranks else ('AUDIT_EQ' if aud=='audit' else 'SERVICE_EQ')

def check(key,left,right):
    if left!=right: raise SystemExit(f'{key}: {left!r} != {right!r}')

def main():
    ids=tuple(r.name for r in PLAN)
    common=dict(STATE_UNKNOWN=1,OTHER_STATE=1,OUTCOME_DIFF=1,OUTCOME_UNKNOWN=1,BLOCKED=1)
    service=dict(common,SERVICE_EQ=5)
    audit_table=dict(common,AUDIT_EQ=1,EVIDENCE_UNKNOWN=2,EVIDENCE_DIFF=1,NEEDS_BASELINE=1)
    tests=[('service',audit(ids,PLAN,'service'),service),
           ('audit',audit(ids,PLAN,'audit'),audit_table),
           ('reverse',audit(ids,PLAN[::-1],'audit'),audit_table),
           ('missing',audit(ids,PLAN[1:],'audit'),'COVERAGE'),
           ('duplicate',audit(ids,PLAN[:-1]+PLAN[:1],'service'),'COVERAGE'),
           ('service without witness',decide(PLAN[1],'service'),'SERVICE_EQ'),
           ('audit without witness',decide(PLAN[1],'audit'),'EVIDENCE_UNKNOWN'),
           ('old generation',decide(PLAN[4],'service'),'OTHER_STATE'),
           ('old baseline',decide(PLAN[7],'audit'),'NEEDS_BASELINE')]
    for t in tests: check(*t)
    n=0
    for a,g,o,w,b,t,u in product(('legacy','new','unknown'),(1,3),
            ('same','different','unknown'),('same','missing','changed'),('fresh','stale'),
            (False,True),('service','audit')):
        r=Row('x',a,g,o,w,b,t)
        check((r,u),decide(r,u),ref(r,u)); n+=1
    print('LN049 synthetic fallback fidelity')
    print(f'fixed={len(tests)} evidence_grid={n}')
    print('planned=10; service equivalence=5, audit equivalence=1')
    print('audit blockers within service-equivalent: missing=2 changed=1 baseline=1')
    print('same old content does not match new restored generation')

if __name__=='__main__': main()
