"""SYNTHETIC ONLY: labelled paper resource buckets, never allocates actual pool objects."""
from itertools import product

# central-free, cache-a-free, cache-b-free, borrowed-a, borrowed-b
FIXTURE=(("get",0,4),("put",0,4),("get",1,5),("get",1,4),
         ("flush",0,2),("get",1,2),("put",1,2),("get",0,3),
         ("put",1,4),("flush",1,4))


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def take(q,actor,n):
    c,b=actor+1,actor+3
    if q[0]+q[c]<n:
        return q,"SHORT"
    own=min(q[c],n)
    p=list(q)
    p[c]-=own
    p[0]-=n-own
    p[b]+=n
    return tuple(p),"OK"


def take_ref(q,actor,n):
    blocks=[]
    marker=0
    for size in q:
        blocks.append(set(range(marker,marker+size)))
        marker+=size
    c,b=actor+1,actor+3
    chosen=[]
    for origin in (c,0):
        for item in sorted(blocks[origin]):
            if len(chosen)<n:
                chosen.append((origin,item))
    if len(chosen)!=n:
        return q,"SHORT"
    for origin,item in chosen:
        blocks[origin].remove(item)
        blocks[b].add(item)
    check(set.union(*blocks),set(range(marker)))
    return tuple(map(len,blocks)),"OK"


def step(q,op,actor,n):
    if type(n) is not int or n<0 or actor not in (0,1):
        return q,"INVALID"
    if op=="get":
        return take(q,actor,n)
    start,end=(actor+3,actor+1) if op=="put" else (
        (actor+1,0) if op=="flush" else (None,None))
    if start is None or q[start]<n:
        return q,"INVALID"
    p=list(q)
    p[start]-=n
    p[end]+=n
    return tuple(p),"OK"


def main():
    q=(8,0,0,0,0)
    rows=[]
    for tick,(op,actor,n) in enumerate(FIXTURE):
        p,out=step(q,op,actor,n)
        check(sum(p),8)
        rows.append((tick,op,actor,n,out,p,sum(p[:3]),p[0]+p[actor+1]))
        q=p
    fixed=[
        (rows[1][5:],((4,4,0,0,0),8,8)),
        (rows[2][4:],("SHORT",(4,4,0,0,0),8,4)),
        (rows[3][5],(0,4,0,0,4)),(rows[4][5],(2,2,0,0,4)),
        (rows[5][5],(0,2,0,0,6)),(rows[6][5],(0,2,2,0,4)),
        (rows[7][4],"SHORT"),(rows[8][5],(0,2,6,0,0)),
        (rows[9][5],(4,2,2,0,0)),
        (step((4,0,0,0,0),"put",0,1),((4,0,0,0,0),"INVALID")),
        (step((4,0,0,0,0),"flush",1,-1),((4,0,0,0,0),"INVALID")),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    for state in product(range(4),repeat=5):
        for actor,asked in product(range(2),range(6)):
            check(take(state,actor,asked),take_ref(state,actor,asked))
            n+=1
    check(n,12288)
    print("SYNTHETIC ONLY: tick op actor request status state free-total reachable-post")
    print(*rows,sep="\n")
    print(f"{len(fixed)} fixed + {n} independent slot contrasts passed")


if __name__=="__main__":
    main()
