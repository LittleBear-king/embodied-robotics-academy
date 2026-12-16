from fractions import Fraction as Q
from itertools import product

# Shape x printed border. Every token and probability is fictitious.
CELLS = ((0,0),(0,1),(1,0),(1,1))
P=(Q(1,2),Q(0),Q(0),Q(1,2))
FREQUENCY=(Q(3,4),Q(0),Q(0),Q(1,4))
NEW=(Q(1,4),)*4
ANTI=(Q(0),Q(1,2),Q(1,2),Q(0))

def direct(p,q):
    return sum(abs(x-y) for x,y in zip(p,q))/2, sum(y for x,y in zip(p,q) if not x)

def event_scan(p,q):
    diffs = tuple(y-x for x,y in zip(p,q))
    tv = max(abs(sum(a*d for a,d in zip(mask,diffs)))
             for mask in product((0,1),repeat=4))
    unseen=max(sum(y for a,y in zip(mask,q) if a)
               for mask in product((0,1),repeat=4)
               if not any(a and x for a,x in zip(mask,p)))
    return tv,unseen

def grid(n):
    for a,b,c in product(range(n+1),repeat=3):
        d=n-a-b-c
        if d>=0:
            yield tuple(Q(z,n) for z in (a,b,c,d))

def marginal(x,axis):
    return tuple(sum(v for key,v in zip(CELLS,x) if key[axis]==level)
                 for level in (0,1))

def conditional(x,a):
    z=marginal(x,0)[a]
    return tuple(v/z for k,v in zip(CELLS,x) if k[0]==a) if z else None

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

for q,t in ((FREQUENCY,(Q(1,4),Q(0))),(NEW,(Q(1,2),Q(1,2))),
            (ANTI,(Q(1),Q(1)))):
    need(direct(P,q)==event_scan(P,q)==t,'fixture')
need(all(marginal(ANTI,i)==marginal(P,i)==marginal(NEW,i) for i in (0,1)),
     'same marginal witnesses')
need(conditional(P,0)==(Q(1),Q(0)) and conditional(ANTI,0)==(Q(0),Q(1)),
     'conditional contradiction')
need(conditional((Q(0),Q(0),Q(1),Q(0)),0) is None,'empty conditional row')
known={0:Q(1,4),3:Q(1,2)}
A=sum(NEW[i]*v for i,v in known.items())
bounds={sum(q*(known[i] if i in known else value[i]) for i,q in enumerate(NEW))
        for value in product((0,1),repeat=4)}
need((min(bounds),max(bounds))==(A,A+direct(P,NEW)[1])==(Q(3,16),Q(11,16)),
     'sharp bounded paper risks')
n=0
for p,q in product(tuple(grid(4)),repeat=2):
    got=direct(p,q)
    need(got==event_scan(p,q) and 0<=got[1]<=got[0]<=1,'exhaustive finite mass')
    if marginal(p,0)==marginal(q,0):
        w=marginal(p,0)
        cond=sum(w[a]*sum(abs(u-v) for u,v in zip(conditional(p,a),conditional(q,a)))/2
                 for a in (0,1) if w[a])
        need(cond==got[0],'conditional decomposition under same marginal')
    n+=1
print('frequency / new / opposite:',*[direct(P,q) for q in (FREQUENCY,NEW,ANTI)])
print('partial loss / finite cases:',(min(bounds),max(bounds)),n)

triples=tuple(product((0,1),repeat=3))
even={k for k in triples if sum(k)%2==0}
odd=set(triples)-even
need(not (even&odd) and len(even)==len(odd)==4,'two disjoint parity supports')
for i,j in ((0,1),(0,2),(1,2)):
    need({(k[i],k[j]) for k in even}=={(k[i],k[j]) for k in odd}
         ==set(product((0,1),repeat=2)),'two-way coverage hides triples')
print('two-way coverage counterexample:',len(even),len(odd),len(even&odd))
same_tv_new_support=(Q(1,2),Q(1,4),Q(0),Q(1,4))
need(direct(P,same_tv_new_support)==event_scan(P,same_tv_new_support)==(Q(1,4),Q(1,4)),
     'same TV distinct unsupported mass')
need(direct(NEW,P)==(Q(1,2),Q(0)), 'directional absence, symmetric TV')
for q in (P,FREQUENCY,NEW,ANTI,same_tv_new_support):
    vals=tuple(abs(sum((y-x)*k for x,y,k in zip(P,q,mask)))
               for mask in product((0,1),repeat=4))
    need(max(vals)==direct(P,q)[0], 'sharp fixed indicator witness')
