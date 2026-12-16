from functools import lru_cache
from itertools import permutations, product
import numpy as np


def exhaustive(colors, edges, ref):
    n=len(colors)
    rank={v:i for i,v in enumerate(ref)}
    best,count=None,0
    for row in permutations(range(n)):
        pos={v:i for i,v in enumerate(row)}
        if any(pos[a]>=pos[b] for a,b in edges):
            continue
        c=sum(colors[a]!=colors[b] for a,b in zip(row,row[1:]))
        d=sum(rank[a]>rank[b] for i,a in enumerate(row) for b in row[i+1:])
        score=(c,d)
        if best is None or score<best:
            best,count=score,1
        elif score==best:
            count+=1
    return best,count


def compressed(colors,edges,ref):
    n=len(colors)
    pre=[0]*n
    for u,v in edges:
        pre[v]|=1<<u
    positions=np.empty(n,dtype=int)
    positions[list(ref)]=np.arange(n)
    indices=np.arange(n)
    complete=(1<<n)-1

    @lru_cache(None)
    def dp(mask,tail):
        if mask==complete:
            return (0,0),1
        best,count=None,0
        placed=((mask>>indices)&1).astype(bool)
        for v in range(n):
            if mask&(1<<v) or pre[v]&~mask:
                continue
            data,mult=dp(mask|(1<<v),v)
            if not mult:
                continue
            extra=int(np.count_nonzero(placed & (positions>positions[v])))
            score=(data[0]+int(tail>=0 and colors[tail]!=colors[v]),data[1]+extra)
            if best is None or score<best:
                best,count=score,mult
            elif score==best:
                count+=mult
        return best,count

    return dp(0,-1)


def need(ok,name):
    if not ok:
        raise RuntimeError(name)


def check(colors,edges,ref):
    a=exhaustive(colors,edges,ref)
    need(a==compressed(colors,edges,ref),(colors,edges,ref))
    return a


def main():
    n=3
    possible=tuple((a,b) for a,b in product(range(n),repeat=2) if a!=b)
    count=0
    for bits in product(range(2),repeat=len(possible)):
        edges=tuple(e for bit,e in zip(bits,possible) if bit)
        for colors in product(range(2),repeat=n):
            for ref in permutations(range(n)):
                check(colors,edges,ref)
                count+=1
    colors=(0,1,0,1,0,1)
    ref=tuple(range(6))
    edges=((0,3),(1,2),(2,5),(3,4))
    a=check(colors,edges,ref)
    need(a[0]==(3,1) and a[1]>0,"primary certificate")
    need(check(colors,edges+((0,4),),ref)==a,"transitive edge")
    need(check(colors,edges+((4,0),),ref)==(None,0),"cycle")
    need(check((0,)*6,edges,ref)==((0,0),1),"monochrome")
    need(check(colors,edges,(0,1,3,2,4,5))==((3,0),1),"changed reference")
    need(check((0,1,0),(),(0,1,2))==((1,1),2),"optimal ties")
    print(f"paper only: {count} finite dictionaries and 6 fixed controls")
    print("full permutations and subset-tail NumPy scores agree")


if __name__ == "__main__":
    main()
