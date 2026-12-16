from math import gcd, lcm
from itertools import product


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def ceil_div(x,d):
    return -((-x)//d)


def common_closed(p,a,q,b,lo,hi):
    if p <= 0 or q <= 0 or lo > hi:
        raise ValueError("invalid static paper grid")
    g=gcd(p,q)
    if (b-a)%g:
        return ()
    modulus=q//g
    u=0 if modulus==1 else (((b-a)//g)*pow(p//g,-1,modulus))%modulus
    start=a+p*u
    period=lcm(p,q)
    lower=ceil_div(lo-start,period)
    upper=(hi-start)//period
    return tuple(start+period*k for k in range(lower,upper+1))


def direct(p,a,q,b,lo,hi):
    return tuple(n for n in range(lo,hi+1) if (n-a)%p==0 and (n-b)%q==0)


def reference(p,a,n,lo,include):
    boundary=n if include else n-1
    k=a+p*((boundary-a)//p)
    return k if k>=lo else None


def direct_reference(p,a,n,lo,include):
    candidates=(k for k in range(lo,n+int(include)) if (k-a)%p==0)
    return max(candidates,default=None)


def main():
    check("named co-occurrence",common_closed(4,1,6,3,0,29),(9,21))
    check("incompatible paper even/odd",common_closed(4,1,6,2,0,29),())
    check("smaller closed window no result",common_closed(4,1,6,3,0,8),())
    check("right endpoint included",common_closed(4,1,6,3,0,9),(9,))
    check("negative closed window",common_closed(4,1,6,3,-4,0),(-3,))
    check("documented alternative anchor",common_closed(6,2,9,5,0,30),(14,))
    check("skinny modulus one",common_closed(6,2,3,2,-5,10),(-4,2,8))
    check("anchored local labels",common_closed(4,1-8,6,3-8,0,15),(1,13))
    check("independent local labels",tuple(n-8 for n in direct(4,1,6,3,8,23)),(1,13))
    check("known inclusive references",tuple(reference(4,1,n,9,True) for n in (9,15,21)),(9,13,21))
    check("known strict references",tuple(reference(4,1,n,9,False) for n in (9,15,21)),(None,13,17))
    check("known unrestricted strict sample",reference(4,1,9,0,False),5)
    check("nearest future is not a valid predecessor",reference(5,0,4,0,True),0)
    for p,q in ((0,6),(4,-1)):
        try:
            common_closed(p,0,q,0,0,1)
        except ValueError as e:
            check("invalid step rejected",str(e),"invalid static paper grid")
        else:
            raise ValueError("invalid step accepted")
    bands=tuple((p,a) for p in range(1,8) for a in range(p))
    windows=((-5,4),(0,11),(9,9),(8,23))
    joint=0
    predecessor=0
    for (p,a),(q,b),(lo,hi) in product(bands,bands,windows):
        check("independent exhaustive paper-grid set",common_closed(p,a,q,b,lo,hi),
              direct(p,a,q,b,lo,hi))
        joint+=1
    for (p,a),(lo,hi),include in product(bands,windows,(True,False)):
        for n in range(lo,hi+1):
            check("independent predecessor scan",reference(p,a,n,lo,include),
                  direct_reference(p,a,n,lo,include))
            predecessor+=1
    check("closed-grid sample count",joint,3136)
    check("closed predecessor sample count",predecessor,2184)
    print("HM053 offline paper grid arithmetic PASS")
    print(f"common-grid comparisons={joint}; predecessor-policy comparisons={predecessor}")
    print("fixed incompatible phase, negative window, one-point boundary, local labels, strict/inclusive PASS")


if __name__ == "__main__":
    main()
