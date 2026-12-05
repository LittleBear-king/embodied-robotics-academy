from fractions import Fraction as Q
from itertools import product

def model(n,m):
    k=n+m
    if not k:
        return None
    p=Q(m,k)
    mu=4*p-2
    winners=tuple(value for value,count in ((-2,n),(2,m)) if count==max(n,m))
    return p,mu,winners

def weighted(n,m,a,p):
    k=n+m
    if not k:
        return None
    return Q(n*(-2-a)**2+m*(2-a)**2,k),Q(n*p*p+m*(1-p)**2,k)

def expanded(n,m,a,p):
    ys=(-2,)*n+(2,)*m
    if not ys:
        return None
    return (Q(sum((y-a)**2 for y in ys),len(ys)),
            Q(sum((p-int(y==2))**2 for y in ys),len(ys)))

def check(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    check(model(4,4),(Q(1,2),0,(-2,2)))
    check(model(3,1),(Q(1,4),-1,(-2,)))
    check(model(1,3),(Q(3,4),1,(2,)))
    check(model(0,0),None)
    check(weighted(4,4,0,Q(1,2)),(4,Q(1,4)))
    check(weighted(4,4,2,Q(1,2)),(8,Q(1,4)))
    check(weighted(3,1,-1,Q(1,4))[1],Q(3,16))
    check(weighted(3,1,-1,Q(1,2))[1],Q(1,4))
    independent=tuple(product((-2,2),repeat=2))
    coherent=((-2,-2),(2,2))
    check((Q(sum(x not in coherent for x in independent),len(independent)),
           Q(sum(x not in coherent for x in coherent),len(coherent))), (Q(1,2),0))
    n_test=0
    for n,m,a,pp in product(range(9),range(9),range(-3,4),range(5)):
        p=Q(pp,4)
        check(weighted(n,m,a,p),expanded(n,m,a,p))
        if n+m:
            fitted,mu,_=model(n,m)
            check(weighted(n,m,a,p)[0]-weighted(n,m,mu,fitted)[0],(a-mu)**2)
            check(weighted(n,m,a,p)[1]-weighted(n,m,mu,fitted)[1],(p-fitted)**2)
        n_test+=1
    check(n_test,2835)
    print("9 anchors; 2835 cases: weighted risks == expanded sample risks")
    print("pooled mean 0 unsupported; contexts P(+)=1/4,3/4; independent token sampling creates 1/2 mixed sequences")

if __name__=="__main__":
    main()
