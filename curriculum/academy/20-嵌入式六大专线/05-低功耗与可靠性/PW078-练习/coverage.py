"""Synthetic coverage only. No instruments, files or network."""
from itertools import combinations, product

BITS=(0,1)
FULL=tuple(product(BITS,repeat=3))
LEGAL=FULL[:-1]
REQUIRED=(0,0,1)
AXES=tuple(combinations(range(3),2))
EVEN=((0,0,0),(0,1,1),(1,0,1),(1,1,0))
def marks(row):
    return {(i,j,row[i],row[j]) for i,j in AXES}
def assess(rows):
    valid={c for row in rows if row in LEGAL for c in marks(row)}
    keys={c for row in LEGAL for c in marks(row)}
    return keys-valid,REQUIRED in rows,tuple(row for row in rows if row not in LEGAL)
def witness(rows):
    keys=set()
    for i,j in AXES:
        for x,y in product(BITS,repeat=2):
            if (any(a[i]==x and a[j]==y for a in LEGAL)
                and not any(a[i]==x and a[j]==y for a in rows if a in LEGAL)):
                keys.add((i,j,x,y))
    return keys,any(r==REQUIRED for r in rows),tuple(r for r in rows if not (r in FULL and r!=FULL[-1]))
def conclude(missing,need,invalid):
    return not missing and need and not invalid
def main():
    cases=[
        ((),12,False,0),
        (EVEN,0,False,0),
        ((*EVEN,REQUIRED),0,True,0),
        ((REQUIRED,)*5,9,True,0),
        ((*EVEN,FULL[-1]),0,False,1),
        ((*EVEN,REQUIRED,FULL[-1]),0,True,1),
        (tuple(LEGAL),0,True,0),
        (((0,0,2),),12,False,1),
    ]
    for rows,miss,need,inv in cases:
        answer=assess(rows)
        if (len(answer[0]),answer[1],len(answer[2]))!=(miss,need,inv) or answer!=witness(rows):
            raise RuntimeError(rows)
    subsets=0
    passing=[]
    for n in range(9):
        for rows in combinations(FULL,n):
            a=assess(rows)
            if a!=witness(rows):
                raise RuntimeError(rows)
            if conclude(*a):
                passing.append(n)
            subsets+=1
    if len(passing)!=5 or min(passing)!=5 or subsets!=256:
        raise RuntimeError(passing)
    print(f'anchors={len(cases)} subsets={subsets} pass={len(passing)} min_rows={min(passing)} no_io=true')
if __name__=='__main__':
    main()
