"""Paper errors and synthetic episodes; no model, real data, or device."""
from itertools import product
from fractions import Fraction as Q

def must(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def loss(xs):
    return Q(sum(x*x for x in xs),len(xs))

def success(xs,t):
    return Q(sum(-t<=x<=t for x in xs),len(xs))

def main():
    a,b=(0,3),(2,2)
    must((loss(a),loss(b),success(a,1),success(b,1))==
         (Q(9,2),4,Q(1,2),0),'rank reversal')
    g,h=((0,0),(2,2)),((0,2),(0,2))
    for episodes,expected in ((g,Q(1,2)),(h,0)):
        must(loss(sum(episodes,()))==2,'same loss')
        must(Q(sum(all(x<=1 for x in e) for e in episodes),2)==expected,
             'episode difference')
    moments=0
    # Integral errors: noncoverage at radius t incurs at least (t+1)^2.
    for n in range(1,6):
        for xs in product(range(-3,4),repeat=n):
            for t in (0,1,2):
                bad=len([x for x in xs if x not in range(-t,t+1)])
                must(Q(bad,n)==1-success(xs,t),(xs,t))
                must(Q(bad,n)*(t+1)**2<=loss(xs),(xs,t))
                moments+=1
    marginals=0
    for n in range(1,8):
        claimed={}
        for p,q in product(range(n+1),repeat=2):
            claimed[p,q]=(max(0,p+q-n),min(p,q))
        seen={}
        for x,y in product(product((0,1),repeat=n),repeat=2):
            intersection=sum(a*b for a,b in zip(x,y))
            seen.setdefault((sum(x),sum(y)),set()).add(intersection)
            marginals+=1
        for k,(lo,hi) in claimed.items():
            must(seen[k]==set(range(lo,hi+1)),(n,k))
    must((moments,marginals)==(58821,21844),(moments,marginals))
    print('A/B MSE=9/2,4; point success=1/2,0')
    print('equal MSE=2; grouped episode success=1/2 vs 0')
    print('integer moment checks=58821; paired binary worlds=21844')

if __name__=='__main__':
    main()
