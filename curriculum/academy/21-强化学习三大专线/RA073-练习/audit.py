"""Offline common-random-number evidence; exact finite populations and scenario joins."""
from dataclasses import dataclass,replace
from fractions import Fraction as F
from itertools import product
import hashlib,json,random

METHODS=('base','candidate')
LIMIT=(-4,8)
@dataclass(frozen=True)
class Slot:
    task:str
    block:str
    printed_seed:int
    scene:str
    plan:str
@dataclass(frozen=True)
class Result:
    slot:Slot
    method:str
    score:int|None
PLAN=tuple(Slot('paper-task',x,41+i,'world-'+x,'protocol-v1')
           for i,x in enumerate(('a','b','c','d')))
BASE=(0,2,4,6)
CAND=(1,1,5,7)
ROWS=tuple(Result(s,m,v) for s,b,c in zip(PLAN,BASE,CAND) for m,v in zip(METHODS,(b,c)))
MISSING=tuple(replace(r,score=None) if (r.slot.block,r.method)==('b','candidate') else r for r in ROWS)

def mean(xs):
    xs=tuple(xs)
    if not xs:raise ValueError('empty')
    return F(sum(xs),len(xs))
def var(xs):
    xs=tuple(xs);v=mean(xs)
    return mean((x-v)**2 for x in xs)
def cov(a,b):
    if len(a)!=len(b):raise ValueError('unmatched')
    u,v=mean(a),mean(b)
    return mean((x-u)*(y-v) for x,y in zip(a,b))

def pairs(plan,rows):
    frozen={}
    for s in plan:
        key=(s.task,s.block)
        if not all((s.task,s.block,s.scene,s.plan)) or key in frozen:
            raise ValueError('invalid plan')
        frozen[key]=s
    if not frozen:raise ValueError('empty plan')
    out={}
    for row in rows:
        key=(row.slot.task,row.slot.block)
        cell=(*key,row.method)
        if frozen.get(key)!=row.slot or row.method not in METHODS or cell in out:
            raise ValueError('incompatible scene contract or duplicate result')
        if row.score is not None and (type(row.score) is not int or not LIMIT[0]<=row.score<=LIMIT[1]):
            raise ValueError('score outside frozen support')
        out[cell]=row.score
    if set(out)!={(*key,m) for key in frozen for m in METHODS}:raise ValueError('unknown must be explicitly registered')
    return tuple((out[(*k,'base')],out[(*k,'candidate')]) for k in sorted(frozen))

def bounds(ab):
    def interval(v):
        return LIMIT if v is None else (v,v)
    delta=[]
    for a,b in ab:
        l1,u1=interval(a);l2,u2=interval(b);delta.append((l2-u1,u2-l1))
    complete=all(a is not None and b is not None for a,b in ab)
    return mean(v[0] for v in delta),mean(v[1] for v in delta),complete

def legacy(seed,extra):
    rng=random.Random(seed)
    for _ in range(extra):rng.getrandbits(64)
    return tuple(rng.getrandbits(64) for _ in range(3))

def named_event(seed,task,block,stream,event):
    raw=json.dumps(['paper-v1',seed,task,block,stream,event],ensure_ascii=True,separators=(',',':')).encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:8],'big')

def independent(xs,ys):
    return tuple(b-a for a,b in product(xs,ys))

def main():
    ab=pairs(PLAN,ROWS);a,b=map(tuple,zip(*ab))
    print('means / marginal vars',mean(a),mean(b),var(a),var(b))
    for label,z in [('true paired',b),('reverse audit only',b[::-1])]:
        d=tuple(y-x for x,y in zip(a,z))
        print(label,'deltas',d,'mean',mean(d),'cov',cov(a,z),'var',var(d))
    print('independent finite product variance',var(independent(a,b)))
    print('unknown B:b bounds',*bounds(pairs(PLAN,MISSING)))
    events=tuple(named_event(41,'paper-task','a','disturbance',i) for i in range(3))
    print('same printed seed, consumption-shift equal?',legacy(41,0)==legacy(41,1))
    print('named events',events)
if __name__=='__main__':main()
