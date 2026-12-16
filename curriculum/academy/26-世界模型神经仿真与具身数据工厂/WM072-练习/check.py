from fractions import Fraction as Q
from itertools import product

LEFT=(-1,-2)
RIGHT=(1,2)
PATHS=(LEFT,RIGHT)

def ade(a,b):
    return Q(sum(abs(x-y) for x,y in zip(a,b)),len(a))

def brier(p, outcome):
    return sum((x-(j==outcome))**2 for j,x in enumerate(p))

def literal_expected(q,p):
    return sum(pr*brier(p,i) for i,pr in enumerate(q))

def quadratic_expected(q,p):
    return 1-sum(x*x for x in q)+sum((a-b)**2 for a,b in zip(q,p))

def hit_grid(n):
    for a,b in product(range(n+1),repeat=2):
        if a+b<=n:
            yield tuple(Q(x,n) for x in (a,b,n-a-b))

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

fair=(Q(1,2),Q(1,2))
mean=tuple(sum(r[j]*p for r,p in zip(PATHS,fair)) for j in range(2))
need(mean==(0,0) and mean not in PATHS,'illegal paper mean')
need(ade(mean,LEFT)==Q(3,2) and ade(LEFT,RIGHT)==3,'metric scales')
for probs in (fair,(Q(3,4),Q(1,4)),(Q(1),Q(0))):
    oracle=sum(q*min(ade(k,y) for k in PATHS) for q,y in zip(fair,PATHS))
    sampled=sum(a*b*ade(p,y) for a,p in zip(probs,PATHS) for b,y in zip(fair,PATHS))
    need(oracle==0 and sampled==Q(3,2),'oracle versus locked predictions')
truth=(Q(3,4),Q(1,4))
need(literal_expected(truth,truth)==Q(3,8)
     and literal_expected(truth,truth[::-1])==Q(7,8),'same candidates different probabilities')
n=0
for q,p in product(tuple(hit_grid(8)),repeat=2):
    need(literal_expected(q,p)==quadratic_expected(q,p),'strict proper score identity')
    if p!=q:
        need(literal_expected(q,p)>literal_expected(q,q),'strictness')
    n+=1

def variance_decomp(ps):
    states=(-2,2)
    cond_means=tuple(p*states[0]+(1-p)*states[1] for p in ps)
    mu=sum(cond_means)/len(ps)
    within=sum(p*(states[0]-m)**2+(1-p)*(states[1]-m)**2
               for p,m in zip(ps,cond_means))/len(ps)
    between=sum((m-mu)**2 for m in cond_means)/len(ps)
    raw=sum(p*(states[0]-mu)**2+(1-p)*(states[1]-mu)**2
            for p in ps)/len(ps)
    need(within+between==raw,'variance decomposition')
    return within,between,raw

checks=((fair,(4,0,4)),((Q(1,4),Q(3,4)),(3,1,4)),((Q(0),Q(1)),(0,4,4)))
for ps,result in checks:
    need(variance_decomp(ps)==result,'same pooled end distribution')
for a,b in product(range(9),repeat=2):
    ps=(Q(a,8),Q(b,8))
    pbar=sum(ps)/2
    w=16*sum(p*(1-p) for p in ps)/2
    v=16*sum((p-pbar)**2 for p in ps)/2
    t=16*pbar*(1-pbar)
    need(variance_decomp(ps)==(w,v,t),'independent moment route')
print('illegal mean / oracle / locked ADE:',mean,0,Q(3,2))
print('proper score correct vs reversed:',Q(3,8),Q(7,8))
print('proper-score / variance exact cases:',n,81)
print('same pooled triples:',[variance_decomp(ps) for ps,_ in checks])

def best_sampled(k):
    generation=list(product(PATHS,repeat=k))
    return sum((min(ade(c,y) for c in choices) for choices in generation
                for y in PATHS), Q(0))/(len(generation)*len(PATHS))

for k in range(1,7):
    need(best_sampled(k)==Q(3,2**k),'oracle improves with candidates only')
print('sampled candidates k=1 / k=4 oracle:',best_sampled(1),best_sampled(4))

for a,b in product(range(9),repeat=2):
    p0,p1=(Q(a,8),1-Q(a,8)),(Q(b,8),1-Q(b,8))
    mix=tuple((x+y)/2 for x,y in zip(p0,p1))
    spread=sum((x-m)**2+(y-m)**2 for x,y,m in zip(p0,p1,mix))/2
    for outcome in (0,1):
        need((brier(p0,outcome)+brier(p1,outcome))/2-brier(mix,outcome)==spread,
             'mixture vs member-average score')
