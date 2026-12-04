"""Synthetic observation matrix, no external inputs, network, or hardware."""
from dataclasses import dataclass, replace
from itertools import product

WORLDS={
    'power': (1,1,0,0,0),
    'thermal': (1,0,1,0,0),
    'energy': (1,0,0,1,0),
    'lease': (0,0,0,0,1),
}
FIELDS=('summary','power','thermal','energy','lease')

@dataclass(frozen=True)
class Row:
    field: str
    value: int
    epoch: str='A'
    tick: int=4
    role: str='qualified-state'

def review(rows, closed):
    facts={}
    rejected=[]
    for r in rows:
        if (r.field not in FIELDS or type(r.value) is not int or r.value not in (0,1)
            or (r.epoch,r.tick,r.role)!=('A',4,'qualified-state')):
            rejected.append(r.field)
            continue
        facts.setdefault(r.field,set()).add(r.value)
    valid=tuple(f for f in FIELDS if f in facts)
    if any(len(s)>1 for s in facts.values()):
        return 'CONFLICT',(),valid,tuple(rejected)
    eligible=tuple(w for w,s in WORLDS.items()
                   if all(s[FIELDS.index(f)] in facts[f] for f in valid))
    status=('UNEXPLAINED' if not eligible else 'AMBIGUOUS' if len(eligible)>1
            else 'CANDIDATE_ONLY' if not closed else 'UNIQUE_IN_MODEL')
    return status,eligible,valid,tuple(rejected)

def eq(a,b):
    if a!=b:
        raise RuntimeError((a,b))

base=Row('summary',1)
eq(review([base],True)[:2],('AMBIGUOUS',('power','thermal','energy')))
eq(review([base,Row('thermal',1)],False)[:2],('CANDIDATE_ONLY',('thermal',)))
eq(review([base,Row('thermal',1)],True)[:2],('UNIQUE_IN_MODEL',('thermal',)))
eq(review([base,Row('thermal',0)],True)[:2],('AMBIGUOUS',('power','energy')))
eq(review([base,Row('lease',1)],True)[:2],('UNEXPLAINED',()))
eq(review([base,replace(base,value=0)],True)[:2],('CONFLICT',()))
eq(review([base,replace(base,value=0,epoch='B')],True),
   ('AMBIGUOUS',('power','thermal','energy'),('summary',),('summary',)))
eq(review([base,replace(Row('thermal',1),role='notification')],True)[0],'AMBIGUOUS')
eq(review([base,replace(Row('thermal',1),tick=5)],True)[0],'AMBIGUOUS')
eq(review([],False)[:2],('AMBIGUOUS',tuple(WORLDS)))
eq(review([Row('summary',0)],True)[:2],('UNIQUE_IN_MODEL',('lease',)))

# Independent column incidence lists; do not derive from WORLDS.
occur=(set('PTE'),set('P'),set('T'),set('E'),set('L'))
names={'P':'power','T':'thermal','E':'energy','L':'lease'}
count=0
for encoded,closed in product(product((None,0,1,'both'),repeat=5),(False,True)):
    rows=[]
    left=set(names)
    for k,x in enumerate(encoded):
        if x=='both':
            rows.extend((Row(FIELDS[k],0),Row(FIELDS[k],1)))
        elif x is not None:
            rows.append(Row(FIELDS[k],x))
            left &= occur[k] if x==1 else set(names)-occur[k]
    expected=tuple(names[k] for k in 'PTEL' if k in left)
    if 'both' in encoded:
        want=('CONFLICT',())
    else:
        class_table={0:'UNEXPLAINED',1:'UNIQUE_IN_MODEL' if closed else 'CANDIDATE_ONLY',
                     2:'AMBIGUOUS',3:'AMBIGUOUS',4:'AMBIGUOUS'}
        want=(class_table[len(left)],expected)
    eq(review(rows,closed)[:2],want)
    eq(review(rows[::-1],closed),review(rows,closed))
    count+=1
print(f'MC080: 11 fixed cases, {count} independent matrix contrasts passed')
