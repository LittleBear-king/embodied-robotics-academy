"""SYNTHETIC ONLY: paper LRU and tagged accesses; no clocks or hardware."""
from itertools import product

FLOWS = tuple("fghffghf")
FIXED = (0,0,0,0,0,0,0,0)
MOVED = (0,0,1,1,0,0,1,1)
IRQ = (2,2)


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def run(flows,cpus,capacity):
    cache=[[],[]]
    last={}
    table=[]
    hits=[0,0]
    misses=[0,0]
    migrations=[0,0]
    for step,(f,cpu) in enumerate(zip(flows,cpus,strict=True)):
        migrated=f in last and last[f]!=cpu
        if migrated:
            migrations[cpu]+=1
        last[f]=cpu
        slots=cache[cpu]
        hit=f in slots
        if hit:
            hits[cpu]+=1
            slots.remove(f)
        else:
            misses[cpu]+=1
        slots.append(f)
        if len(slots)>capacity:
            del slots[0]
        table.append((step,f,cpu,migrated,hit,tuple(slots)))
    return table,tuple(hits),tuple(misses),tuple(migrations)


def oracle(flows,cpus,capacity):
    history=[]
    result=[]
    for f,cpu in zip(flows,cpus,strict=True):
        global_prior=[c for k,c in history if k==f]
        same=[k for k,c in history if c==cpu]
        try:
            index=len(same)-1-same[::-1].index(f)
            hit=len(set(same[index+1:])) < capacity
        except ValueError:
            hit=False
        result.append((bool(global_prior and global_prior[-1]!=cpu),hit))
        history.append((f,cpu))
    return result


def main():
    a,b,c,d=(run(FLOWS,style,cap) for style,cap in
             ((FIXED,2),(MOVED,2),(FIXED,3),(MOVED,3)))
    warm=run(tuple("fff"),(0,1,0),1)
    fixed=[
        (a[1:],((1,0),(7,0),(0,0))),
        (b[1:],((2,2),(2,2),(1,2))),
        (c[1:],((5,0),(3,0),(0,0))),
        (d[1:],((2,2),(2,2),(1,2))),
        (warm[0][-1][3:5],(True,True)),
        (a[0][3][3:5],(False,False)),
        (a[0][-1][3:5],(False,False)),
        (run(("f",),(0,),0)[1:],((0,0),(1,0),(0,0))),
    ]
    for got,want in fixed:
        check(got,want)
    n=0
    modes=tuple(product("abc",range(2)))
    for inputs in product(modes,repeat=4):
        fs,cs=zip(*inputs)
        for cap in range(4):
            table,hit,miss,migr=run(fs,cs,cap)
            check([r[3:5] for r in table],oracle(fs,cs,cap))
            check(sum(hit)+sum(miss),4)
            n+=1
    check(n,5184)
    print("SYNTHETIC ONLY: independent IRQ",IRQ)
    for label, data in zip(("fixed2","moved2","fixed3","moved3"),(a,b,c,d)):
        print(label,*data[0],sep="\n")
        print("hit miss migration by CPU:",*data[1:])
    print(f"{len(fixed)} fixed + {n} independent reuse-distance contrasts passed")


if __name__=="__main__":
    main()
