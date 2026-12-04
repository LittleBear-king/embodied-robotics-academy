"""Synthetic claim review, no external inputs, clock, instruments, or devices."""
from dataclasses import dataclass, replace
from itertools import product

@dataclass(frozen=True)
class Card:
    scope:str='MODEL'
    source:str='synthetic'
    identity:str='A'
    units:object=True
    identifiable:object=True
    residual:object=True
    holdout:object=True

def decide(card):
    if card.identity is None or card.source is None:
        return 'UNKNOWN'
    if card.identity!='A':
        return 'MISMATCH'
    if card.source!='synthetic' or card.scope not in ('MODEL','PHYSICAL'):
        return 'OUT_OF_SCOPE'
    if card.scope=='PHYSICAL':
        return 'REQUIRES_REAL_EVIDENCE'
    checks=(card.units,card.identifiable,card.residual,card.holdout)
    if False in checks:
        return 'BLOCKED'
    if None in checks:
        return 'UNKNOWN'
    return 'PAPER_ONLY'

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

clean=Card()
for card,want in [
    (clean,'PAPER_ONLY'),
    (replace(clean,scope='PHYSICAL'),'REQUIRES_REAL_EVIDENCE'),
    (replace(clean,identity='B'),'MISMATCH'),
    (replace(clean,identity=None),'UNKNOWN'),
    (replace(clean,source=None),'UNKNOWN'),
    (replace(clean,source='real'),'OUT_OF_SCOPE'),
    (replace(clean,identifiable=False),'BLOCKED'),
    (replace(clean,residual=False),'BLOCKED'),
    (replace(clean,holdout=False),'BLOCKED'),
    (replace(clean,units=None),'UNKNOWN'),
    (replace(clean,units=None,holdout=False),'BLOCKED'),
]:
    eq(decide(card),want)

# Independent table: grade packet from the set of missing or contradicted witnesses.
count=0
fields=('units','identifiable','residual','holdout')
table={(0,0):'PAPER_ONLY',(0,1):'UNKNOWN',(1,0):'BLOCKED',(1,1):'BLOCKED'}
for v,scope in product(product((True,False,None),repeat=4),('MODEL','PHYSICAL')):
    missing={f for f,x in zip(fields,v) if x is None}
    denied={f for f,x in zip(fields,v) if x is False}
    want='REQUIRES_REAL_EVIDENCE' if scope=='PHYSICAL' else table[(bool(denied),bool(missing))]
    eq(decide(replace(clean,scope=scope,**dict(zip(fields,v)))),want)
    count+=1

deck=[
    ('R',clean),('L',replace(clean,residual=False)),
    ('decay',replace(clean,units=None)),('inertia',clean),
    ('rank',replace(clean,identifiable=False)),('friction',clean),
    ('delay',replace(clean,identifiable=False)),
    ('binding',replace(clean,identity='B')),('temperature',replace(clean,holdout=False)),
    ('real-claim',replace(clean,scope='PHYSICAL')),
]
eq(tuple(decide(c) for _,c in deck),
   ('PAPER_ONLY','BLOCKED','UNKNOWN','PAPER_ONLY','BLOCKED','PAPER_ONLY',
    'BLOCKED','MISMATCH','BLOCKED','REQUIRES_REAL_EVIDENCE'))
print(f'MC090: 11 fixed gates, {count} independent evidence contrasts; 10 named paper claim rows')
