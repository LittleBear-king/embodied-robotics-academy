from collections import defaultdict
from fractions import Fraction as F
from itertools import product

M = ((1,1,1,1),(0,0,1,1),(0,1,0,1))
J = (0,0,0,1)
D = (0,0,1,1)

def matvec(a,x):
    return tuple(sum(q*v for q,v in zip(row,x)) for row in a)

def eliminate(a,b=None):
    n=len(a[0])
    w=[list(map(F,row)) + ([] if b is None else [F(b[i])]) for i,row in enumerate(a)]
    k=0
    pivots=[]
    for j in range(n):
        cand=next((i for i in range(k,len(w)) if w[i][j]),None)
        if cand is None:
            continue
        w[k],w[cand]=w[cand],w[k]
        denom=w[k][j]
        w[k]=[x/denom for x in w[k]]
        for i,row in enumerate(w):
            if i!=k:
                q=row[j]
                w[i]=[v-q*y for v,y in zip(row,w[k])]
        pivots.append(j)
        k+=1
    if b is None:
        return len(pivots)
    if len(pivots)!=n or any(not any(r[:n]) and r[n] for r in w):
        raise ValueError('not uniquely consistent')
    return tuple(w[i][-1] for i in range(n))

def reconstruction(x,y,t):
    return 1-x-y+t,y-t,x-t,t

def grid(n):
    for a,b,c in product(range(n+1),repeat=3):
        d=n-a-b-c
        if d>=0:
            yield tuple(F(i,n) for i in (a,b,c,d))

def need(ok,message):
    if not ok:
        raise RuntimeError(message)

need(eliminate(M)==3 and eliminate(M+(D,))==3 and eliminate(M+(J,))==4,
     'candidate observation ranks')
diag=(F(1,2),0,0,F(1,2))
anti=(0,F(1,2),F(1,2),0)
need(matvec(M,diag)==matvec(M,anti),'same marginals')
need(matvec(M+(J,),diag)!=matvec(M+(J,),anti),'same-card joint witness')
try:
    eliminate(M,matvec(M,diag))
except ValueError:
    pass
else:
    raise RuntimeError('singular matrix accepted')
count=0
fibers=defaultdict(list)
for p in grid(12):
    y=matvec(M+(J,),p)
    need(eliminate(M+(J,),y)==reconstruction(*y[1:])==p,'exact inversion')
    fibers[y[1:3]].append(y[-1])
    count+=1
for (x,y),fiber in fibers.items():
    lo=max(0,x+y-1)
    hi=min(x,y)
    need(set(fiber)=={F(t,12) for t in range(int(12*lo),int(12*hi)+1)},'sharp fibers')
perm=(2,0,3,1)
p=tuple(F(i,12) for i in (1,2,4,5))
perm_matrix=tuple(tuple(row[i] for i in perm) for row in M+(J,))
need(matvec(perm_matrix,tuple(p[i] for i in perm))==matvec(M+(J,),p),'label ambiguity')
for eps in (F(1),F(1,10),F(1,100)):
    weak=M+(tuple((1-eps)*a+eps*b for a,b in zip(D,J)),)
    delta=F(1,1000)
    p=tuple(F(1,4) for _ in range(4))
    y=matvec(weak,p)
    q=eliminate(weak,y[:3]+(y[3]+delta,))
    need(eliminate(weak)==4 and all(0<=v<=1 for v in q),'full rank and feasible')
    need(sum(abs(a-b) for a,b in zip(p,q))==4*delta/eps,'exact amplification')
print('ranks:',eliminate(M),eliminate(M+(D,)),eliminate(M+(J,)))
print('grid points / marginal fibers:',count,len(fibers))
print('weak witness amplification L1:',4,40,400)
need(reconstruction(0,F(1,2),0)==(F(1,2),F(1,2),0,0),'boundary fiber singleton')
bad=eliminate(M+(J,),(1,F(1,4),F(1,4),F(1,2)))
need(any(v<0 for v in bad),'full rank does not imply simplex feasibility')
