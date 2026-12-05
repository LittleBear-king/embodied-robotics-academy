"""Paper groups and exact fractions only; no model, files, data or device."""
from itertools import product
from fractions import Fraction as Q

A=((0,0,0),(8,))
B=((7,),(7,))

def must(ok, info):
    if not ok:
        raise RuntimeError(info)

def mean(xs):
    return Q(sum(xs),len(xs))

def prototype(groups, root_equal):
    return mean(tuple(map(mean,groups)) if root_equal else sum(groups,()))

def near(x,p,q):
    da,db=(x-p)**2,(x-q)**2
    return 'A' if da<db else 'B' if db<da else 'TIE'

def midpoint(x,p,q):
    if p==q or Q(2)*x==p+q:
        return 'TIE'
    return 'A' if ((Q(2)*x<p+q)==(p<q)) else 'B'

def eligible(support,query):
    if any(x is None for x in support+query):
        return 'UNKNOWN'
    return 'OVERLAP' if set(support)&set(query) else 'DISJOINT'

def main():
    pa,pb=prototype(A,False),prototype(B,False)
    qa,qb=prototype(A,True),prototype(B,True)
    must((pa,pb,qa,qb)==(2,7,4,7),'anchors')
    must((near(5,pa,pb),near(5,qa,qb))==('B','A'),'flip')
    must(prototype(((0,0,0,0),(8,)),True)==qa,'copy invariance')
    must(prototype(((0,0,0,0),(8,)),False)==Q(8,5),'effect of repeated row')
    must(eligible(('root-1',),('root-1',))=='OVERLAP','root alias')
    must(eligible(('root-1',),(None,))=='UNKNOWN','missing provenance')
    must(eligible(('root-1',),('root-2',))=='DISJOINT','distinct known')
    vals=tuple(Q(i,2) for i in range(-8,9))
    n=0
    for x,p,q in product(vals,repeat=3):
        must(near(x,p,q)==midpoint(x,p,q),(x,p,q))
        n+=1
    groups=0
    for v,w,k in product(range(-4,5),range(-4,5),range(1,6)):
        x=((v,)*k,(w,))
        p=prototype(x,True)
        pool=prototype(x,False)
        must(p==Q(v+w,2) and pool==Q(k*v+w,k+1),(v,w,k))
        must(prototype(((v,)*(k+1),(w,)),True)==p,(v,w,k))
        groups+=1
    must((n,groups)==(4913,405),(n,groups))
    print('row prototypes A=2 B=7; root prototypes A=4 B=7')
    print('query x=5: row=B, root=A; same root cannot be held out')
    print('independent midpoint checks=4913; replication checks=405')

if __name__=='__main__':
    main()
