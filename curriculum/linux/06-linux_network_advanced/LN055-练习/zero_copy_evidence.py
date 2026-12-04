"""Immutable teaching labels; not an AF_XDP client or actual copy measurement."""
from itertools import product
from typing import NamedTuple

class Path(NamedTuple):
    planned: str
    scope: str
    capable: str
    effective: str
    boundary: str
    other_copy: bool

GOOD=Path('want-zero','current','yes','zero','alias',False)
STAGES=('APP','PUBLISHED','WORK','RECEIPT','RECLAIMED')
STEPS=('submit','take','receipt','reclaim')

def evaluate(p):
    if p.scope!='current': return 'UNATTRIBUTED'
    if p.effective=='unknown': return 'UNKNOWN'
    if p.effective=='copy':
        return 'COPY_WITNESS' if p.boundary=='copy' else (
            'UNKNOWN' if p.boundary=='unknown' else 'CONFLICT')
    if p.capable=='unknown' or p.boundary=='unknown':
        return 'UNKNOWN'
    if p.capable!='yes' or p.boundary!='alias':
        return 'CONFLICT'
    return 'BOUNDARY_ZERO'

def paper_history(events):
    pos=0
    denied=[]
    trace=[STAGES[pos]]
    for i,e in enumerate(events):
        if pos<len(STEPS) and e==STEPS[pos]:
            pos+=1
        else:
            denied.append(i)
        trace.append(STAGES[pos])
    return tuple(trace),tuple(denied)

def reference(p):
    if p.scope=='old': return 'UNATTRIBUTED'
    heads={'copy':{'copy':'COPY_WITNESS','alias':'CONFLICT','unknown':'UNKNOWN'},
           'unknown':dict.fromkeys(('copy','alias','unknown'),'UNKNOWN'),
           'zero':{
               'yes':{'copy':'CONFLICT','alias':'BOUNDARY_ZERO','unknown':'UNKNOWN'},
               'no':{'copy':'CONFLICT','alias':'CONFLICT','unknown':'UNKNOWN'},
               'unknown':dict.fromkeys(('copy','alias','unknown'),'UNKNOWN')}}
    leaf=heads[p.effective]
    return leaf[p.capable][p.boundary] if p.effective=='zero' else leaf[p.boundary]

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    trace=paper_history(STEPS)
    copied=GOOD._replace(effective='copy',boundary='copy')
    paired=((paper_history(STEPS),evaluate(GOOD)),(paper_history(STEPS),evaluate(copied)))
    fixed=[
        ('paired paths', paired, ((trace,'BOUNDARY_ZERO'),(trace,'COPY_WITNESS'))),
        ('full',evaluate(GOOD),'BOUNDARY_ZERO'),
        ('request only',evaluate(GOOD._replace(effective='unknown')),'UNKNOWN'),
        ('capability only',evaluate(GOOD._replace(boundary='unknown')),'UNKNOWN'),
        ('rest of pipeline',evaluate(GOOD._replace(other_copy=True)),'BOUNDARY_ZERO'),
        ('scope',evaluate(GOOD._replace(scope='old')),'UNATTRIBUTED'),
        ('contradiction',evaluate(GOOD._replace(capable='no')),'CONFLICT'),
        ('copy',evaluate(GOOD._replace(effective='copy',boundary='copy')),'COPY_WITNESS'),
        ('same finish',trace,(STAGES,())),
        ('early reclaim',paper_history(('submit','reclaim','take','receipt','reclaim')),
                            (('APP','PUBLISHED','PUBLISHED','WORK','RECEIPT','RECLAIMED'),(1,))),
    ]
    for t in fixed: check(*t)
    n=0
    for v in product(('want-zero','neutral'),('current','old'),('yes','no','unknown'),
                     ('zero','copy','unknown'),('alias','copy','unknown'),(False,True)):
        p=Path(*v); check(p,evaluate(p),reference(p)); n+=1
    print('LN055 synthetic zero-copy evidence')
    print(f'fixed={len(fixed)} evidence_grid={n}')
    print('same paper state history in both modes; local boundary witness differs')
    print('scope mismatch, unknown, conflict and boundary-qualified remain distinct')
    print('other copies do not invalidate the qualified narrow boundary, nor vanish from the chain')

if __name__=='__main__': main()
