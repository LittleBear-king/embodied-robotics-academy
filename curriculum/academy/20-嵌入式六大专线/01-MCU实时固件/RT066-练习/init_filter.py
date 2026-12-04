"""Paper first-order filter in exact rational coordinates."""
from fractions import Fraction as F
from itertools import product
import sys


def run(samples,alpha,initial):
    state=initial
    out=[]
    for x in samples:
        if x is None:
            out.append(None)
        elif state is None:
            state=x
            out.append(state)
        else:
            state=alpha*x+(1-alpha)*state
            out.append(state)
    return out


def oracle(samples,alpha,initial):
    beta=1-alpha
    out=[]
    for i,x in enumerate(samples):
        if x is None:
            out.append(None)
            continue
        accepted=[v for v in samples[:i+1] if v is not None]
        if initial is None:
            first=accepted.pop(0)
        else:
            first=initial
        n=len(accepted)
        answer=beta**n*first
        answer+= alpha*sum((beta**(n-1-j)*v for j,v in enumerate(accepted)),F(0))
        out.append(answer)
    return out


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    a=F(1,4)
    jump=[F(8)]*4
    tests=(
      (jump,a,F(0),[F(2),F(7,2),F(37,8),F(175,32)]),
      (jump,a,None,[F(8)]*4),
      (jump,a,F(4),[F(5),F(23,4),F(101,16),F(431,64)]),
      ([None,F(8),None,F(4)],a,None,[None,F(8),None,F(7)]),
      ([None,F(8),None,F(4)],a,F(0),[None,F(2),None,F(5,2)]),
    )
    for x,g,s,w in tests:
        check(run(x,g,s),w)
        check(oracle(x,g,s),w)
    n=0
    for xs,alpha,y0 in product(product((None,F(-4),F(0),F(8)),repeat=5),
                               (F(1,4),F(1,2),F(3,4),F(1)),
                               (None,F(-2),F(0),F(4))):
        actual=run(xs,alpha,y0)
        check(actual,oracle(xs,alpha,y0))
        if y0 is not None:
            other=run(xs,alpha,y0+2)
            k=0
            for a1,a2 in zip(actual,other):
                if a1 is not None:
                    k+=1
                    check(a2-a1,2*(1-alpha)**k)
        n+=1
    print(f"{len(tests)} anchors; {n} independent rational histories")
    if "report" in sys.argv:
        for _,_,_,w in tests:
            print(*(str(v) if v is not None else "missing" for v in w))


if __name__=="__main__":
    main()
