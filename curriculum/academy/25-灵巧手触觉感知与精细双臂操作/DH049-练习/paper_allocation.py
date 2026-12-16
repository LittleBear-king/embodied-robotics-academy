from itertools import combinations, product
import numpy as np


def certificate(c,d,edge):
    bad=None
    best=0
    for n in range(len(d)+1):
        for subset in combinations(range(len(d)),n):
            nbr=tuple(b for b in range(len(c)) if any(edge[b][j] for j in subset))
            gap=sum(d[j] for j in subset)-sum(c[b] for b in nbr)
            if gap>best:
                best,bad=gap,(subset,nbr)
    return best,bad


def enumerate_best(c,d,edge):
    rows=[]
    for k,size in enumerate(c):
        choices=[range(size+1) if flag else (0,) for flag in edge[k]]
        rows.append(tuple(r for r in product(*choices) if sum(r)<=size))
    goal=np.array(d)
    best=-1
    witness=None
    for candidate in product(*rows):
        matrix=np.asarray(candidate,dtype=int)
        filled=matrix.sum(axis=0)
        if np.any(filled>goal):
            continue
        score=int(filled.sum())
        if score>best:
            best,witness=score,matrix
    return best,witness


def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)


def check(c,d,edge):
    gap,bad=certificate(c,d,edge)
    value,m=enumerate_best(c,d,edge)
    need(value==sum(d)-gap,(c,d,edge))
    need(m is not None and np.all(m.sum(axis=1)<=np.asarray(c)), "capacities")
    need(np.all(m.sum(axis=0)<=np.asarray(d)) and np.all(m[~np.asarray(edge,bool)]==0), "paper permissions")
    if bad is not None:
        subset,nbr=bad
        need(tuple(np.flatnonzero(np.asarray(edge)[:,subset].any(axis=1)))==nbr,"neighborhood")
        need(sum(d[i] for i in subset)>sum(c[i] for i in nbr),"deficit")
    else:
        need(np.all(m.sum(axis=0)==np.asarray(d)),"full witness")
    return gap,bad


def main():
    count=0
    for cap in product(range(3),repeat=2):
        for demand in product(range(3),repeat=2):
            for bits in product((False,True),repeat=4):
                check(cap,demand,(bits[:2],bits[2:]))
                count+=1
    old=((True,True,False),(False,False,True))
    new=((True,True,False),(False,True,True))
    need(check((3,4),(2,2,1),old)==(1,((0,1),(0,))),"local bottleneck")
    need(check((3,7),(2,2,1),old)[0]==1,"remote extra box")
    need(check((3,4),(2,2,1),new)[0]==0,"permission repair")
    need(check((1,),(1,1,1),((True,True,True),))[0]==2,"overlapping deficits")
    need(check((3,),(0,0),((False,False),))[0]==0,"zero demand")
    need(check((3,),(1,),((False,),))[0]==1,"forbidden relation")
    print(f"paper only: {count} finite dictionaries and 6 fixed controls")
    print("neighbor deficits and independent NumPy allocation agree")


if __name__ == "__main__":
    main()
