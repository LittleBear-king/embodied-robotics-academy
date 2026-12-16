from fractions import Fraction as F
from itertools import product, combinations_with_replacement

import numpy as np


P=np.array([[0,1,0],[0,0,1],[1,0,0]],dtype=int)


def exact_rows(h, phases):
    return [tuple(h[(i-k)%3] for i in range(3)) for k in phases]


def numeric_rows(h, phases):
    return [tuple((np.asarray(h)@np.linalg.matrix_power(P,k)).tolist()) for k in phases]


def rank(a):
    table=[list(map(F,row)) for row in a]
    if not table:
        return 0
    r=0
    for c in range(len(table[0])):
        t=next((j for j in range(r,len(table)) if table[j][c]),None)
        if t is None:
            continue
        table[t],table[r]=table[r],table[t]
        v=table[r][c]
        table[r]=[x/v for x in table[r]]
        for i in range(r+1,len(table)):
            w=table[i][c]
            table[i]=[x-w*y for x,y in zip(table[i],table[r])]
        r+=1
    return r


def nrank(a):
    return np.linalg.matrix_rank(np.array(a,dtype=float)) if a else 0


def need(ok,name):
    if not ok:
        raise RuntimeError(name)


def obs(rows,target,fn):
    return fn(rows+[tuple(target)])==fn(rows)


def compatible(rows,y,fn):
    return fn([(*r,v) for r,v in zip(rows,y)])==fn(rows)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def main():
    targets=((1,0,0),(1,0,-1),(1,1,1))
    count=0
    for h in product(range(2),repeat=3):
        for n in range(1,4):
            for phases in combinations_with_replacement(range(6),n):
                a,b=exact_rows(h,phases),numeric_rows(h,phases)
                need(a==b and rank(a)==nrank(b),(h,phases))
                for q in targets:
                    need(obs(a,q,rank)==obs(b,q,nrank),(h,phases,q))
                for y in product(range(2),repeat=n):
                    need(compatible(a,y,rank)==compatible(b,y,nrank),(h,phases,y))
                    count+=1
    h=(1,1,0)
    main_rows=exact_rows(h,(0,1,2))
    need(rank(main_rows)==3 and tuple(dot(r,(2,3,5)) for r in main_rows)==(5,8,7),"full")
    repeated=exact_rows(h,(0,3,6))
    need(rank(repeated)==1,"aliased")
    short=main_rows[:2]
    need(obs(short,(1,0,-1),rank) and not obs(short,(1,0,0),rank),"target")
    need(all(dot(r,(1,-1,1))==0 for r in short),"zero direction")
    need(rank(exact_rows((1,1,1),(0,1,2)))==1,"invariant total")
    need(not compatible(repeated,(5,6,5),rank),"contradiction")
    need(all(dot((*r,1),(1,1,1,-2))==0 for r in main_rows),"shared offset")
    print(f"paper only: {count} finite record combinations and 7 fixed controls")
    print("rational row evidence and NumPy powers/ranks agree")


if __name__ == "__main__":
    main()
