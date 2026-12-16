"""WM054 paper-only interval acceptance on a common integer toy axis."""
from itertools import product

def label(a,b,L,R):
    if not a < b or not L < R:
        raise ValueError("positive half-open intervals required")
    if L <= a and b <= R:
        return "inside"
    if b <= L or R <= a:
        return "outside"
    return "crosses"

def cells(a,b,L,R):
    exposed=set(range(a,b))
    intended=set(range(L,R))
    common=exposed&intended
    if common == exposed:
        return "inside"
    if not common:
        return "outside"
    return "crosses"

def uncertain(a0,a1,b0,b1,L,R):
    if not(a0<=a1<b0<=b1 and L<R):
        raise ValueError("invalid endpoint box")
    if L<=a0 and b1<=R:
        return "inside"
    if b1<=L or R<=a0:
        return "outside"
    return "review"

def require(ok):
    if not ok:
        raise RuntimeError("classification mismatch")

def main():
    exact=0
    boxes=0
    for a,b,L,R in product(range(6),repeat=4):
        if a<b and L<R:
            require(label(a,b,L,R)==cells(a,b,L,R))
            exact+=1
    for a0,a1,b0,b1,L,R in product(range(6),repeat=6):
        if a0<=a1<b0<=b1 and L<R:
            answers={cells(a,b,L,R) for a in range(a0,a1+1) for b in range(b0,b1+1)}
            result=answers.pop() if len(answers)==1 and "crosses" not in answers else "review"
            require(uncertain(a0,a1,b0,b1,L,R)==result)
            boxes+=1
    require(label(0,2,2,4)=="outside")
    require(label(2,3,2,4)=="inside")
    require(label(1,3,2,4)=="crosses")
    require(label(2,4,2,5)=="inside" and uncertain(1,2,4,4,2,5)=="review")
    rows=[label(i,i+2,0,2) for i in range(3)]
    require(rows==["inside","crosses","outside"])
    print("known/exhaustive comparisons:",exact)
    print("endpoint box/exhaustive comparisons:",boxes)
    print("three paper rows:",*rows)

if __name__=="__main__":
    main()
