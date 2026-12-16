from fractions import Fraction as F
from itertools import product
from math import ceil,floor


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def permitted(x,y,total,xbox,ybox,delta):
    L,U=xbox
    M,N=ybox
    return (type(x) is int and type(y) is int and x+y==total
            and L<=x<=U and M<=y<=N and abs(x-y)<=delta)


def enumerate_pages(total,xbox,ybox,delta):
    return tuple((x,y) for x,y in product(range(xbox[0],xbox[1]+1),
                                         range(ybox[0],ybox[1]+1))
                 if permitted(x,y,total,xbox,ybox,delta))


def eliminated(total,xbox,ybox,delta):
    lo=max(xbox[0],total-ybox[1],ceil(F(total-delta,2)))
    hi=min(xbox[1],total-ybox[0],floor(F(total+delta,2)))
    return tuple((x,total-x) for x in range(lo,hi+1))


def top(pages, score):
    if not pages:
        return ()
    highest=max(score(x) for x,_ in pages)
    return tuple((x,y) for x,y in pages if score(x)==highest)


def main():
    def fit(x):
        return 2*x-1
    def alternative(x):
        return fit(x)-3*(x-1)*(x-4)
    def flat(x):
        return 0
    for x,s in ((1,1),(4,7)):
        check("fixed affine samples",fit(x),s)
        check("alternative matches fixed samples",alternative(x),s)
    base=(6,(2,4),(2,4),2)
    legal=enumerate_pages(*base)
    check("fixed allowable pages",legal,((2,4),(3,3),(4,2)))
    full=tuple((x,6-x) for x in range(7))
    check("unconstrained high score",top(full,fit),((6,0),))
    check("bounded rank only within eligible pages",top(legal,fit),((4,2),))
    check("same fit anchors different eligible winner",top(legal,alternative),((3,3),))
    check("flat ranking leaves ties",top(legal,flat),legal)
    first_two=sorted(full,key=lambda row:-fit(row[0]))[:2]
    check("premature truncation intentionally misses all", tuple(p for p in first_two if p in legal),())
    check("missing total witness rejected",permitted(2,2,*base),False)
    check("noninteger source witness rejected",permitted(F(5,2),F(7,2),*base),False)
    check("boundary positive controls", (permitted(2,4,*base),permitted(4,2,*base)),(True,True))
    check("fixed no solution",enumerate_pages(9,(2,4),(2,4),2),())
    check("wider bins still limited by difference",enumerate_pages(6,(1,5),(1,5),2),legal)
    check("wider bounds adding permission changes eligible set",enumerate_pages(6,(1,5),(1,5),4),
          ((1,5),(2,4),(3,3),(4,2),(5,1)))
    check("box-by-box clipping fails total",permitted(4,4,*base),False)
    check("single fixed penalty can still pick outside",100-10>max(fit(x) for x,_ in legal),True)
    check("zero-width error gap does not prove strict ranking",(7-1)==(5+1),True)

    xboxes=((0,0),(0,2),(0,5),(1,4),(2,4))
    yboxes=((0,0),(0,3),(1,4),(2,4))
    n=0
    for xbox,ybox,total,delta in product(xboxes,yboxes,range(10),range(5)):
        check("independent feasible set by exact integer elimination",
              eliminated(total,xbox,ybox,delta), enumerate_pages(total,xbox,ybox,delta))
        n+=1
    check("small exact grid size",n,1000)
    print("HM055 offline paper ranking and fixed-boundary checks PASS")
    print(f"independent contract comparisons={n}; canonical eligible pages=3")
    print("retained score alternatives, strict edges, domain rejection and prefilter counterexamples PASS")


if __name__=="__main__":
    main()
