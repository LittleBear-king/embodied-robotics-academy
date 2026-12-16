from fractions import Fraction as Q
from itertools import product

# Entirely fictional color-texture cards.
KEYS=tuple(product((0,1),repeat=2))
MATCHED=(3,1,1,3)
INDEPENDENT=(2,2,2,2)
DIAGONAL=(4,0,0,4)

def population(counts):
    return tuple(key for key,n in zip(KEYS,counts) for _ in range(n))

def mean(a):
    return Q(sum(a),len(a))

def variance(a):
    m=mean(a)
    return mean(tuple((x-m)**2 for x in a))

def direct(ms, a, b):
    p=[a(x,y) for x,y in ms]
    q=[b(x,y) for x,y in ms]
    d=tuple(x-y for x,y in zip(p,q))
    apart=tuple(x-y for x in p for y in q)
    return mean(d),variance(d),variance(apart)

def algebra(counts,a,b):
    n=sum(counts)
    weights=tuple(Q(c,n) for c in counts)
    u=tuple(a(*k) for k in KEYS)
    v=tuple(b(*k) for k in KEYS)
    mu=sum(w*x for w,x in zip(weights,u))
    mv=sum(w*x for w,x in zip(weights,v))
    va=sum(w*x*x for w,x in zip(weights,u))-mu**2
    vb=sum(w*x*x for w,x in zip(weights,v))-mv**2
    cov=sum(w*x*y for w,x,y in zip(weights,u,v))-mu*mv
    return mu-mv,va+vb-2*cov,va+vb

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def score_a(x,y):
    return x+2*y

def score_b(x,y):
    return x+2*y+1-x

p=population(MATCHED)
u=population(INDEPENDENT)
need([mean([r[j] for r in p]) for j in (0,1)] ==
     [mean([r[j] for r in u]) for j in (0,1)] == [Q(1,2)]*2,'marginals')
need(mean([x*y for x,y in p])==Q(3,8) and mean([x*y for x,y in u])==Q(1,4),
     'joint not preserved')
need(not any(x>y for x,y in population(DIAGONAL))
     and Q(sum(x>y for x,y in u),len(u))==Q(1,4),'invalid independent combinations')
pos=direct(p,score_a,score_b)
need(pos==algebra(MATCHED,score_a,score_b)==(Q(-1,2),Q(1,4),Q(11,4)),'positive covariance benefit')
neg=direct(p,lambda x,y:x,lambda x,y:1-x)
need(neg==(Q(0),Q(1),Q(1,2)),'negative covariance costs')
n=0
for c in product(range(5),repeat=4):
    if sum(c)!=4:
        continue
    r=population(c)
    for a,b in product((score_a,score_b,lambda x,y:(1-x),lambda x,y:x*y),repeat=2):
        need(direct(r,a,b)==algebra(c,a,b),'two-route exact comparison')
        n+=1
print('joint preserved vs independent:',Q(3,8),Q(1,4))
print('mean / paired / unpaired variance:',pos,neg)
print('finite exact checks:',n)

partial=[]
for x,y,z in product((0,1),repeat=3):
    cx=sum(u==x for u,v in p)
    cxy=sum((u,v)==(x,y) for u,v in p)
    cxz=sum((u,v)==(x,z) for u,v in p)
    partial.append((Q(cx,len(p))*Q(cxy,cx)*Q(cxz,cx),score_a(x,y)-score_b(x,z)))
mean_part=sum(w*d for w,d in partial)
var_part=sum(w*(d-mean_part)**2 for w,d in partial)
need((mean_part,var_part)==(Q(-1,2),Q(7,4)),'partial sharing math')
need(not any(score_a(*r)>score_b(*r) for r in p) and
     Q(sum(score_a(*r)>score_b(*s) for r,s in product(p,repeat=2)),len(p)**2)==Q(1,4),
     'linear mean unchanged, nonlinear same-card win changes')
print('shared color only / separate-paper win rate:',var_part,Q(1,4))

for k in range(5):
    t=Q(k,8)
    sq=tuple((x-y)**2 for x,y in KEYS)
    masses=(t,Q(1,2)-t,Q(1,2)-t,t)
    need(sum(w*d for w,d in zip(masses,sq))==1-2*t,'coupling variance range')
print('same Bernoulli margins: variance endpoint range 0 to 1')
