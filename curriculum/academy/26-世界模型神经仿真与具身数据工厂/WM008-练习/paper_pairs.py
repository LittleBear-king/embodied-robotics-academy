from fractions import Fraction
from itertools import product
from statistics import median

IDS = ("A","B","C")
TOKENS = (None,(0,0),(0,1),(1,0),(1,1))

def report(d):
    return (Fraction(sum(d),len(d)),median(map(Fraction,d))) if d else (None,None)

def loop(a,b):
    contrasts=[]
    rejected=[]
    for key,x,y in zip(IDS,a,b):
        if x is None or y is None or x[0]!=y[0]:
            rejected.append(key)
        else:
            contrasts.append((key,y[1]-x[1]))
    d=tuple(v for _,v in contrasts)
    return tuple(contrasts),tuple(rejected),report(d)

def relation(a,b):
    left={(key,*r) for key,r in zip(IDS,a) if r is not None}
    right={(key,*r) for key,r in zip(IDS,b) if r is not None}
    solutions=sorted((i,x,y) for i,s,x in left for j,t,y in right if (i,s)==(j,t))
    contrasts=tuple((i,y-x) for i,x,y in solutions)
    rejected=tuple(sorted(set(IDS)-{i for i,x,y in solutions}))
    if not solutions:
        return contrasts,rejected,(None,None)
    n=len(solutions)
    mean=Fraction(sum(y for _,_,y in solutions),n)-Fraction(sum(x for _,x,_ in solutions),n)
    ordered=sorted(y-x for _,x,y in solutions)
    middle=Fraction(ordered[(n-1)//2]+ordered[n//2],2)
    return contrasts,rejected,(mean,middle)

def main():
    pools=tuple(product(TOKENS,repeat=len(IDS)))
    for a,b in product(pools,repeat=2):
        if loop(a,b)!=relation(a,b):
            raise RuntimeError("pairing disagreement")
    checks=[
        (((0,0),(0,1),(1,0)),((0,1),(0,0),(1,1)),(("A",1),("B",-1),("C",1))),
        (((0,0),(0,1),(1,0)),((1,1),(0,0),(1,1)),(("B",-1),("C",1))),
        (((0,0),None,(1,0)),((0,0),(0,1),(1,1)),(("A",0),("C",1))),
        ((None,None,None),((0,1),(0,1),(1,1)),()),
    ]
    for a,b,expected in checks:
        if loop(a,b)[0]!=expected or relation(a,b)[0]!=expected:
            raise RuntimeError("named case")
    a=((0,0),(0,1),(0,0))
    b0=((0,0),(0,1),(0,0))
    b1=((0,1),(0,0),(0,0))
    if loop(a,b0)[0]==loop(a,b1)[0] or loop(a,b0)[2]!=loop(a,b1)[2]:
        raise RuntimeError("marginal trap")
    if loop(*checks[2][:2])[2] != (Fraction(1,2),Fraction(1,2)):
        raise RuntimeError("even median")
    print(f"paired_ledgers={len(pools)**2} named=6")

if __name__ == "__main__":
    main()
