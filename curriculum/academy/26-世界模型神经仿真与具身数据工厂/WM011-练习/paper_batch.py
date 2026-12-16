from collections import defaultdict
from itertools import product

GRID=tuple(product(("A","B"),(0,1),(0,1)))
KINDS=(
    ("A",0,0,0,"none"), ("A",0,0,1,"none"), ("A",0,0,0,"blue"),
    ("A",1,0,0,"none"), ("B",0,1,0,"blue"), ("B",0,1,1,"none"),
    ("C",0,0,0,"none"),
)

def rows(records):
    by_key=defaultdict(set)
    outside=[]
    for env,epoch,step,n,flag in records:
        key=(env,epoch,step)
        if key in GRID:
            by_key[key].add((n,flag))
        else:
            outside.append((env,epoch,step,n,flag))
    return tuple(tuple(sorted(by_key[key])) for key in GRID),tuple(sorted(outside))

def columns(records):
    if not records:
        return ((),)*len(GRID),()
    envs,epochs,steps,ns,flags=zip(*records)
    positions=tuple((envs[i],epochs[i],steps[i]) for i in range(len(ns)))
    slots=[]
    for k in GRID:
        matches=sorted((ns[i],flags[i]) for i,here in enumerate(positions) if here==k)
        slots.append(tuple(x for j,x in enumerate(matches) if j==0 or x!=matches[j-1]))
    outside=tuple(sorted(positions[i]+(ns[i],flags[i]) for i in range(len(ns))
                         if positions[i] not in GRID))
    return tuple(slots),outside

def main():
    n=0
    for width in range(6):
        for records in product(KINDS,repeat=width):
            oracle=rows(records)
            if oracle!=columns(records) or oracle!=rows(records[::-1]):
                raise RuntimeError("exact record mismatch")
            n+=1
    a,b,c,d,e,f,out=KINDS
    tests=(
        ((a,),0,((0,"none"),)),
        ((a,a),0,((0,"none"),)),
        ((a,b),0,((0,"none"),(1,"none"))),
        ((a,c),0,((0,"blue"),(0,"none"))),
        ((d,),0,()),
        ((d,),2,((0,"none"),)),
        ((),0,()),
    )
    for records,i,expect in tests:
        if rows(records)[0][i]!=expect or columns(records)[0][i]!=expect:
            raise RuntimeError("named record check")
    if rows((out,))[1]!=(out,) or columns((out,))[1]!=(out,):
        raise RuntimeError("outside identity lost")
    if rows((e,f))[0][5]==((0,"none"),(1,"blue")):
        raise RuntimeError("independent column sorting")
    print(f"ledgers={n} query_slots={n*len(GRID)} named=9")

if __name__ == "__main__":
    main()
