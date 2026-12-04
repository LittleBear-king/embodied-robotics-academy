"""Paper transformation receipts. No raw packets, network or kernel operations."""
from collections import Counter
from itertools import product
from typing import NamedTuple

class Row(NamedTuple):
    key: str
    inside: bool = True
    visible: bool = True
    kind: str = 'notice'
    requested: str = 'native'
    proof: str = 'native'
    generation: int = 3
    permit: bool = True
    witness: str = 'same'
    delivered: bool = True
    observed: str = 'PASS'
    business: str = 'same'

BASE=tuple(Row(k,**v) for k,v in zip('abcdefgh',(
    {}, {'kind':'status','observed':'DROP'}, {},
    {'visible':False,'observed':'UNKNOWN'},
    {'inside':False,'observed':'UNKNOWN'},
    {'kind':'unknown','observed':'UNKNOWN'},
    {'proof':'generic'}, {},
)))
VAR=tuple(r._replace(**changes) for r,changes in zip(BASE,(
    {},{}, {'delivered':False}, {},{},{},{'witness':'missing'},{'generation':1},
)))

def policy(r):
    if not r.inside: return 'OUTSIDE'
    if not r.visible: return 'PARTIAL'
    if r.kind=='notice': return 'PASS'
    if r.kind=='status': return 'DROP'
    return 'UNTYPED'

def review(r):
    p=policy(r)
    if p not in ('PASS','DROP'): return p
    if not r.permit: return 'UNAPPROVED'
    if (r.requested,r.proof) not in {('native','native'),('native','generic')}: return 'MODE'
    if r.generation!=3: return 'BASELINE'
    if r.observed!=p: return 'ACTION'
    if r.business!='same': return 'RESULT'
    if not r.delivered: return 'LOST'
    if r.witness!='same': return 'WITNESS'
    return 'AUDIT'

def batch(ids,rows):
    keys=[r.key for r in rows]
    if len(set(keys))!=len(keys) or Counter(keys)!=Counter(ids): return 'COVERAGE'
    return (dict(Counter(r.observed for r in rows if r.inside)),
            dict(Counter(review(r) for r in rows)))

MAP={'notice':'PASS','status':'DROP','unknown':'UNTYPED'}
def reference(r):
    p=MAP[r.kind]
    facts=((r.inside,'OUTSIDE'),(r.visible,'PARTIAL'),
           (p!='UNTYPED','UNTYPED'),(r.permit,'UNAPPROVED'),
           ((r.requested,r.proof) in {('native','native'),('native','generic')},'MODE'),
           (r.generation==3,'BASELINE'),(r.observed==p,'ACTION'),
           (r.business=='same','RESULT'),(r.delivered,'LOST'),
           (r.witness=='same','WITNESS'))
    faults={i:tag for i,(verified,tag) in enumerate(facts) if not verified}
    return faults[min(faults)] if faults else 'AUDIT'

def check(k,a,b):
    if a!=b: raise SystemExit(f'{k}: {a!r} != {b!r}')

def main():
    ids=tuple(r.key for r in BASE)
    actions={'PASS':4,'DROP':1,'UNKNOWN':2}
    swapped=tuple(r._replace(observed={'a':'DROP','b':'PASS'}[r.key])
                  if r.key in ('a','b') else r for r in BASE)
    fixed=[
      ('base',batch(ids,BASE),(actions,{'AUDIT':5,'PARTIAL':1,'OUTSIDE':1,'UNTYPED':1})),
      ('variant',batch(ids,VAR),(actions,{'AUDIT':2,'PARTIAL':1,'OUTSIDE':1,
                                        'UNTYPED':1,'LOST':1,'WITNESS':1,'BASELINE':1})),
      ('swapped',batch(ids,swapped),(actions,{'AUDIT':3,'ACTION':2,
                    'PARTIAL':1,'OUTSIDE':1,'UNTYPED':1})),
      ('reverse',batch(ids,VAR[::-1]),batch(ids,VAR)),
      ('missing',batch(ids,VAR[1:]),'COVERAGE'),
      ('repeat',batch(ids,VAR[:-1]+VAR[:1]),'COVERAGE'),
      ('not-authorized',review(BASE[0]._replace(permit=False)),'UNAPPROVED'),
      ('mode',review(BASE[0]._replace(proof='unknown')),'MODE'),
      ('outcome',review(BASE[0]._replace(business='different')),'RESULT'),
      ('action',review(BASE[0]._replace(observed='DROP')),'ACTION'),
    ]
    for t in fixed: check(*t)
    n=0
    for s,v,k,p,g,a,w,d,h,b in product((False,True),(False,True),tuple(MAP),
            ('native','generic','unknown'),(1,3),(False,True),('same','missing'),
            (False,True),('PASS','DROP','UNKNOWN'),('same','different')):
        r=Row('x',s,v,k,'native',p,g,a,w,d,h,b)
        check(r,review(r),reference(r)); n+=1
    print('LN050 synthetic transformation audit')
    print(f'fixed={len(fixed)} evidence_grid={n}')
    print('planned=8 scoped=7 observed pass/drop/unknown=4/1/2 in both')
    print('audit qualified 5 -> 2; isolated blockers lost/witness/baseline')
    print('missing whole row blocks coverage, unlike a known delivery hole')

if __name__=='__main__': main()
