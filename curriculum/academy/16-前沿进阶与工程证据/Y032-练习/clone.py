from fractions import Fraction as Q
from itertools import product

# All targets and state values are toy board numbers, never device commands.
def fit(rows):
    n=len(rows)
    if not n:
        return None
    xbar=Q(sum(x for x,_ in rows),n)
    ybar=Q(sum(y for _,y in rows),n)
    spread=sum((x-xbar)**2 for x,_ in rows)
    if not spread:
        return None
    w=sum((x-xbar)*(y-ybar) for x,y in rows)/spread
    return w,ybar-w*xbar

def oracle(rows):
    n=len(rows)
    xx=sum(x*x for x,_ in rows)
    x=sum(x for x,_ in rows)
    y=sum(y for _,y in rows)
    xy=sum(x*y for x,y in rows)
    d=n*xx-x*x
    return (Q(n*xy-x*y,d),Q(xx*y-x*xy,d)) if d else None

def score(rows,params):
    w,b=params
    return Q(sum((w*x+b-y)**2 for x,y in rows),len(rows))

def replay(params,first_kick=0):
    w,b=params
    x=Q(0)
    out=[]
    for i in range(3):
        x=w*x+b+(first_kick if i==0 else 0)
        out.append(x)
    return tuple(out)

def check(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    train=((0,1),(1,3),(3,7))
    fit_ab=fit(train)
    hold=((2,5),(4,10))
    check(fit_ab,(2,1))
    check(score(train,fit_ab),0)
    check(score(hold,fit_ab),Q(1,2))
    check(fit(((2,3),(2,4))),None)
    check(fit(()),None)
    check(fit(((0,0),(1,2),(2,1))),(Q(1,2),Q(1,2)))
    check(replay(fit_ab),(1,3,7))
    check(replay(fit_ab,Q(1,10)),(Q(11,10),Q(16,5),Q(37,5)))
    check(tuple(b-a for a,b in zip(replay(fit_ab),replay(fit_ab,Q(1,10)))),
          (Q(1,10),Q(1,5),Q(2,5)))
    n=0
    grid=tuple(product(range(-2,3),repeat=2))
    for rows in product(grid,repeat=3):
        p=fit(rows)
        check(p,oracle(rows))
        if p is not None:
            w,b=p
            residual=tuple(w*x+b-y for x,y in rows)
            check((sum(residual),sum(x*r for (x,_),r in zip(rows,residual))),(0,0))
        n+=1
    check(n,15625)
    print("9 anchors; 15625 exact cases: centered fit == determinant normal equations")
    print("train MSE 0, held-out MSE 1/2; analytic paper feedback errors 1/10,1/5,2/5")
if __name__=="__main__":
    main()
