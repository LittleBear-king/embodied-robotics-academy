"""Frozen synthetic one-step benchmark; exact signed gains and support checks."""
from collections import Counter,defaultdict
from dataclasses import dataclass,asdict
from fractions import Fraction as F
import hashlib,json

ACTIONS=('guard','advance')
@dataclass(frozen=True)
class Row:
    ident:str; parent:str; role:str; state:str
    action:str; reward:int
@dataclass(frozen=True)
class Case:
    ident:str; parent:str; role:str; state:str
    guard:int; advance:int

TRAIN=tuple(Row(f'x{i}',f'train-r{i}','train',state,a,r) for i,(state,a,r) in enumerate(
    [('easy','guard',1),('easy','guard',1),('easy','advance',3),
     ('hard','guard',2),('hard','advance',4),('hard','advance',-4)]))
HOLD=tuple(Case(i,'hold-'+i,'holdout',s,g,a) for i,s,g,a in
    [('EN','easy',1,4),('EA','easy',1,-6),('HN','hard',2,3),('HA','hard',2,-5)])

def validate_roles(rows,cases):
    if not rows or not cases:raise ValueError("both partitions required")
    seen=set();groups={}
    for expected,group in [('train',rows),('holdout',cases)]:
        for x in group:
            if x.role!=expected or not x.ident or not x.parent or x.ident in seen:
                raise ValueError("invalid role/identity or duplicate")
            if x.parent in groups and groups[x.parent]!=expected:
                raise ValueError("same parent appears in two partitions")
            seen.add(x.ident);groups[x.parent]=expected

def digest(rows,cases):
    validate_roles(rows,cases)
    rr=sorted((asdict(x) for x in (*rows,*cases)),key=lambda t:t['ident'])
    return hashlib.sha256(json.dumps(rr,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()

def learn(rows,mode):
    if mode not in ('mode','reward'):raise ValueError("bad learner")
    slots=defaultdict(list)
    for r in rows:
        if r.role!='train' or r.action not in ACTIONS:raise ValueError("untrainable record")
        slots[r.state,r.action].append(r.reward)
    policy={}
    for s in sorted(set(k[0] for k in slots)):
        arms=[a for a in ACTIONS if (s,a) in slots]
        def score(a):
            v=slots[s,a]
            return len(v) if mode=='mode' else F(sum(v),len(v))
        policy[s]=max(arms,key=score)
    return policy

def compare(rows,cases,weights=None):
    validate_roles(rows,cases)
    b=learn(rows,'mode'); q=learn(rows,'reward')
    if weights is None:weights={x.ident:F(1) for x in cases}
    if set(weights)!={x.ident for x in cases} or any(not isinstance(w,(int,F)) or w<0 for w in weights.values()) or not sum(weights.values()):
        raise ValueError("weights must be nonnegative, complete, with positive total")
    out=[]
    for x in sorted(cases,key=lambda v:v.ident):
        if x.state not in b or x.state not in q:raise ValueError("evaluation contains unsupported state")
        v0=getattr(x,b[x.state]);v1=getattr(x,q[x.state])
        out.append((x.ident,v0,v1,v1-v0))
    den=sum(weights.values())
    gain=sum((weights[k]*d for k,_,_,d in out),F(0))/den
    return out,gain,b,q

def population_is(mu,pi,reward):
    """Exact expectation over a finite logged-action law, not an empirical multi-step estimator."""
    if set(mu)!=set(ACTIONS) or set(pi)!=set(ACTIONS) or set(reward)!=set(ACTIONS):
        raise ValueError("incompatible action support table")
    for law in (mu,pi):
        if any(not isinstance(x,(int,F)) or x<0 for x in law.values()) or sum(law.values())!=1:
            raise ValueError("invalid action law")
    if any(pi[a]>0 and mu[a]==0 for a in ACTIONS):raise ValueError("no overlap: target value not identified from logs")
    return sum((mu[a]*(F(pi[a])/mu[a])*reward[a] for a in ACTIONS if mu[a]),F(0))

def main():
    records,mean,b,q=compare(TRAIN,HOLD)
    print('dataset sha256',digest(TRAIN,HOLD))
    print('frequency',b,'reward',q)
    for row in records:print(*row)
    print('equal-case gain',mean,'success counts',*(sum(r[i]>=0 for r in records) for i in (1,2)))
    print('weighted adverse gain',compare(TRAIN,HOLD,{'EN':0,'EA':3,'HN':0,'HA':1})[1])
    print('one-step population IS with overlap',population_is({'guard':F(1,2),'advance':F(1,2)}, {'guard':0,'advance':1},{'guard':1,'advance':3}))
if __name__=='__main__':main()
