"""Frozen synthetic task-cluster contract, independent one-score-per-method receipts."""
from dataclasses import dataclass,asdict,replace
from fractions import Fraction as F
from collections import Counter
import hashlib,json

METHODS=('base','candidate')
GROUPS=('flat','rare')
LIMITS=(-6,8)
@dataclass(frozen=True)
class Slot:
    task:str
    cluster:str
    spec:str
@dataclass(frozen=True)
class Receipt:
    task:str
    cluster:str
    spec:str
    method:str
    value:int|None
ROSTER=tuple(Slot(t,g,'contract-v1/'+t) for t,g in
    [('F1','flat'),('F2','flat'),('F3','flat'),('F4','flat'),('R1','rare'),('R2','rare')])
VALUES=((1,3),(0,2),(3,5),(2,4),(3,2),(7,2))
FULL=tuple(Receipt(s.task,s.cluster,s.spec,m,v) for s,vs in zip(ROSTER,VALUES) for m,v in zip(METHODS,vs))
PARTIAL=tuple(replace(r,value=None) if (r.task,r.method)==('R2','candidate') else r for r in FULL)

def validate_roster(roster):
    cells={}
    for s in roster:
        if not s.task or s.task in cells or s.cluster not in GROUPS or not s.spec:
            raise ValueError('bad task roster')
        cells[s.task]=s
    if {s.cluster for s in roster}!=set(GROUPS):raise ValueError('missing cluster')
    return cells

def digest(roster):
    cells=validate_roster(roster)
    raw=json.dumps([asdict(cells[k]) for k in sorted(cells)],sort_keys=True,separators=(',',':')).encode()
    return hashlib.sha256(raw).hexdigest()

def paired_table(roster,receipts):
    expected=validate_roster(roster)
    data={}
    for r in receipts:
        s=expected.get(r.task)
        key=(r.task,r.method)
        if not s or r.spec!=s.spec or r.cluster!=s.cluster or r.method not in METHODS or key in data:
            raise ValueError('duplicate or not in frozen roster')
        if r.value is not None and (type(r.value) is not int or not LIMITS[0]<=r.value<=LIMITS[1]):
            raise ValueError('score outside disclosed support')
        data[key]=r.value
    if set(data)!={(t,m) for t in expected for m in METHODS}:
        raise ValueError('receipt must explicitly show every planned slot, even when unknown')
    return data

def thin_range(value):
    return LIMITS if value is None else (value,value)

def report(roster,receipts,weights=None):
    data=paired_table(roster,receipts)
    weights=dict.fromkeys(GROUPS,1) if weights is None else weights
    if set(weights)!=set(GROUPS) or any(not isinstance(v,(int,F)) or isinstance(v,bool) or v<0 for v in weights.values()) or not sum(weights.values()):
        raise ValueError('bad weights')
    groups={g:[] for g in GROUPS}
    observed=[]
    for s in roster:
        a,b=(data[s.task,m] for m in METHODS)
        if a is not None and b is not None:observed.append(b-a)
        l1,u1=thin_range(a); l2,u2=thin_range(b)
        groups[s.cluster].append((l2-u1,u2-l1))
    means={}
    for g,values in groups.items():
        means[g]=tuple(F(sum(v[i] for v in values),len(values)) for i in (0,1))
    total=sum(weights.values())
    low,high=tuple(sum((weights[g]*means[g][i] for g in GROUPS),F(0))/total for i in (0,1))
    micro=F(sum(observed),len(roster)) if len(observed)==len(roster) else None
    return means,(low,high),micro,len(observed)

def main():
    print('frozen roster',digest(ROSTER))
    for label,rows in [('complete',FULL),('missing rare candidate R2',PARTIAL)]:
        means,bound,micro,k=report(ROSTER,rows)
        print(label,'n paired',k,'cluster bounds',means,'equal-cluster',*bound,'row-micro',micro)
    print('flat-to-rare weight 3:2',*report(ROSTER,FULL,{'flat':3,'rare':2})[1])
    print('flat-to-rare weight 2:1',*report(ROSTER,FULL,{'flat':2,'rare':1})[1])
if __name__=='__main__':main()
