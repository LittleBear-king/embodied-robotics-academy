"""Offline synthetic one-step contextual task; exact population, no learning."""
from fractions import Fraction as F
from itertools import product
from hashlib import sha256
from statistics import mean
import json
CTX=('quiet','noisy')
ACT=('hold','advance')
THRESH={('quiet','hold'):6,('noisy','hold'):4,('quiet','advance'):7,('noisy','advance'):2}
def outcome(c,a,u):
    if (c,a) not in THRESH or type(u) is not int or u not in range(8):
        raise ValueError('unknown context, action or environmental ticket')
    if a=='hold':return 2 if u<THRESH[c,a] else 0
    return 4 if u<THRESH[c,a] else -2

def policy(name,c,v):
    if c not in CTX or type(v) is not int or v not in range(8):
        raise ValueError('invalid policy input')
    if name=='always_hold':return 'hold'
    if name=='always_advance':return 'advance'
    if name=='fair':return ACT[int(v<4)]
    if name=='context':return 'advance' if c=='quiet' else 'hold'
    raise ValueError('unknown policy')

def distribution(name):
    scores=[outcome(c,policy(name,c,v),u) for c,v,u in product(CTX,range(8),range(8))]
    return {v:F(scores.count(v),len(scores)) for v in sorted(set(scores))}

def expectation(name):
    return sum(r*p for r,p in distribution(name).items())

def contrast(paired):
    # Shared context; baseline versus comparator environmental draws are paired or independent.
    diffs=[]
    for c,u in product(CTX,range(8)):
        vs=[u] if paired else range(8)
        for v in vs:
            diffs.append(outcome(c,policy('context',c,0),u)-outcome(c,'hold',v))
    avg=F(sum(diffs),len(diffs))
    return avg,sum((d-avg)**2 for d in diffs)/len(diffs)

def ticket(seed,run,channel):
    if type(seed) is not int or type(run) is not int or run<0 or channel not in ('context','policy','transition','extra'):
        raise ValueError('invalid fixed key')
    # These tickets make deterministic test fixtures, not security randomness or independent training runs.
    return sha256(f'ra002-v1:{seed}:{run}:{channel}'.encode()).digest()[0] % 8

def sample(name,n=16,seed=42,reverse=False,aux=False):
    ids=list(range(n))
    if reverse:ids.reverse()
    out={}
    for k in ids:
        if aux: ticket(seed,k,'extra')
        c=CTX[ticket(seed,k,'context')//4]
        v=ticket(seed,k,'policy'); u=ticket(seed,k,'transition'); a=policy(name,c,v)
        out[k]=(c,a,u,outcome(c,a,u))
    return out

def report():
    return dict(values={name:str(expectation(name)) for name in
                ('always_hold','always_advance','fair','context')},
                paired=list(map(str,contrast(True))), independent=list(map(str,contrast(False))),
                replay=sample('fair'))

if __name__=='__main__': print(json.dumps(report(),ensure_ascii=False,sort_keys=True,indent=2))
