"""Read-only audit of fictitious byte spaces. No device or flashing commands."""
from itertools import combinations, product

CAP={"paper-A":16,"paper-B":16}

def inspect(rows):
    names=set()
    for name,space,start,length in rows:
        if name in names or space not in CAP or type(start) is not int or type(length) is not int:
            return "INVALID", ()
        names.add(name)
        if start<0 or start>=CAP[space] or length<=0 or length>CAP[space]-start:
            return "INVALID", ()
    ordered=sorted(rows,key=lambda r:(r[1],r[2],r[0]))
    open_spans=[]
    active_space=None
    hits=[]
    for name,space,start,length in ordered:
        if space!=active_space:
            open_spans=[]
            active_space=space
        open_spans=[(n,end) for n,end in open_spans if end>start]
        hits.extend(tuple(sorted((n,name))) for n,end in open_spans)
        open_spans.append((name,start+length))
    return ("OVERLAP" if hits else "CLEAR"),tuple(sorted(hits))

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))
A,B="paper-A","paper-B"
cases=(
    ((("x",A,0,4),("y",A,4,4)),("CLEAR",())),
    ((("x",A,0,4),("y",A,3,4)),("OVERLAP",(("x","y"),))),
    ((("x",A,0,4),("y",B,0,4)),("CLEAR",())),
    ((("x",A,0,12),("y",A,2,1),("z",A,4,1)),("OVERLAP",(("x","y"),("x","z")))),
    ((("x",A,15,1),),("CLEAR",())),
    ((("x",A,15,2),),("INVALID",())),
    ((("x",A,0,0),),("INVALID",())),
    ((("x",A,True,1),),("INVALID",())),
    ((("x",A,0,1),("x",B,0,1)),("INVALID",())),
)
for i,(rows,want) in enumerate(cases,1):
    check(inspect(rows),want)
    print(i,*want)

count=0
finite=[(s,start,n) for s in CAP for start in range(4) for n in (1,2,3)]
for spans in product(finite,repeat=3):
    rows=tuple((k,*r) for k,r in zip("xyz",spans))
    cells={k:{(s,i) for i in range(start,start+n)} for k,s,start,n in rows}
    pairs=tuple((a,b) for a,b in combinations("xyz",2) if cells[a]&cells[b])
    check(inspect(rows[::-1]),("OVERLAP" if pairs else "CLEAR",pairs))
    count+=1
print(f"PASS {len(cases)} fixed, {count} independent")
