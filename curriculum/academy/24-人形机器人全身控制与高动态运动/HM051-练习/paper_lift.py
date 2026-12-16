from fractions import Fraction as F
from itertools import product


def check(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def paper_summary(x):
    a,b,c,d = x
    return a+b,c+d


def balanced(y):
    s,t = y
    return F(s,2),F(s,2),F(t,2),F(t,2)


def interval_fill(y, cap):
    A,B,C,D = cap
    s,t = y
    if type(s) is not int or type(t) is not int:
        raise ValueError("paper summary must be integral in this version")
    return {(a,s-a,c,t-c)
            for a in range(max(0,s-B),min(A,s)+1)
            for c in range(max(0,t-D),min(C,t)+1)}


def direct_fill(y, cap):
    return {x for x in product(*(range(i+1) for i in cap))
            if x[0]+x[1] == y[0] and x[2]+x[3] == y[1]}


def score(x):
    a,b,c,d = x
    return 3*a+b-2*c+d


def score_box(y, cap):
    s,t = y
    A,B,C,D = cap
    low_a,high_a=max(0,s-B),min(A,s)
    low_c,high_c=max(0,t-D),min(C,t)
    return s+t+2*low_a-3*high_c,s+t+2*high_a-3*low_c


def main():
    y=(6,4)
    fixed=(4,2,1,3)
    check("fixed detailed paper form",paper_summary(fixed),y)
    check("chooses balanced candidate",balanced(y),(3,3,2,2))
    check("summary round trip",paper_summary(balanced(y)),y)
    check("reverse round trip is not recovery",balanced(paper_summary(fixed))==fixed,False)
    cap=(2,6,3,3)
    candidates=interval_fill(y,cap)
    check("direct main candidates",candidates,direct_fill(y,cap))
    check("main candidate count",len(candidates),9)
    check("unconstrained balanced candidate does not fit named cap",balanced(y) in candidates,False)
    check("fixed feasible fill",(2,4,2,2) in candidates,True)
    check("exact fixed extremes",(min(map(score,candidates)),max(map(score,candidates))),(1,11))
    check("named lower witness",score((0,6,3,1)),1)
    check("named upper witness",score((2,4,1,3)),11)
    joined={x for x in candidates if x[0]==x[2]}
    check("joint restriction does not preserve apparent extreme",
          (min(map(score,joined)),max(map(score,joined))),(8,9))
    check("individual identifiable score",{2*a+2*b-c-d for a,b,c,d in candidates},{8})
    check("individual nonidentifiable score",{a for a,_,_,_ in candidates},{0,1,2})
    check("left total rejected by left capacity",interval_fill((9,4),cap),set())
    check("right total can be legal while left is not",interval_fill((6,4),(2,2,3,3)),set())
    odd=balanced((5,3))
    check("rounding destroys exact totals",paper_summary(tuple(v.numerator//v.denominator for v in odd)),(4,2))
    check("integral alternative preserves exact totals",paper_summary((2,3,1,2)),(5,3))
    try:
        interval_fill((F(3,2),4),cap)
    except ValueError as exc:
        check("explicit integral request enforced",str(exc),"paper summary must be integral in this version")
    else:
        raise ValueError("noninteger summary accepted into integer ledger")
    count=0
    for cap in product(range(3),repeat=4):
        for y in product(range(6),repeat=2):
            via_intervals=interval_fill(y,cap)
            check("independent complete candidate sets",via_intervals,direct_fill(y,cap))
            if via_intervals:
                scores=tuple(map(score,via_intervals))
                check("independent sharp scoring bounds",score_box(y,cap),(min(scores),max(scores)))
            count+=1
    check("complete small grid size",count,2916)
    print("HM051 offline paper summary and detailed representatives PASS")
    print(f"exact capacity-summary cases={count}; main feasible detailed pages=9")
    print("loss, invalid equal split, joint extremes, indivisible ticks, and exact independent sets PASS")


if __name__ == "__main__":
    main()
