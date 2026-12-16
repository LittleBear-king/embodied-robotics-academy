from itertools import product

import numpy as np


RESET = None
SIGNS=(-1,0,1)
MASKS=tuple(tuple(s for i,s in enumerate(SIGNS) if mask&(1<<i))
            for mask in range(1,8))


def exhaustive(row):
    possibilities=[(None,) if choices is None else choices for choices in row]
    result=set()
    for values in product(*possibilities):
        chunks=[[]]
        for v in values:
            if v is None:
                chunks.append([])
            elif v:
                chunks[-1].append(v)
        result.add(sum(x!=y for ch in chunks for x,y in zip(ch,ch[1:])))
    return result


def reachable(row):
    n=len(row)
    states=np.zeros((3,n+1),dtype=bool)
    states[0,0]=True
    for choices in row:
        nxt=np.zeros_like(states)
        if choices is None:
            nxt[0]=states.any(axis=0)
        else:
            for v in choices:
                if v==0:
                    nxt|=states
                else:
                    dest=1 if v==-1 else 2
                    nxt[dest]|=states[0]|states[dest]
                    nxt[dest,1:]|=states[3-dest,:-1]
        states=nxt
    return set(np.flatnonzero(states.any(axis=0)).tolist())


def need(ok,name):
    if not ok:
        raise RuntimeError(name)


def check(row):
    a,b=exhaustive(row),reachable(row)
    need(a==b,(row,a,b))
    return a


def main():
    count=0
    for n in range(5):
        for row in product((*MASKS,RESET),repeat=n):
            check(row)
            count+=1
    right,left,zero=(1,),(-1,),(0,)
    need(check((right,zero,left))=={1},"zero retains")
    need(check((right,RESET,left))=={0},"reset cuts")
    need(check((right,(-1,0),zero,right))=={0,2},"count hole")
    need(check((right,(-1,1),left))=={1},"location can differ")
    need(check((right,(-1,1),(-1,1),left))=={1,3},"independent vs correlated")
    need(check((right,right,RESET,left,right))=={1},"reset not count reset")
    need(check((left,(0,1),zero,left))==check((right,(-1,0),zero,right)),"mirror")
    print(f"paper only: {count} finite symbol rows and 7 fixed controls")
    print("complete explanations and NumPy reachable counts agree")


if __name__ == "__main__":
    main()
