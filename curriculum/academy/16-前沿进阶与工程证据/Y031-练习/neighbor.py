from fractions import Fraction as Q
from itertools import permutations, product

BANK=(
    ("A","g1","v1","settled",1,100,"near-origin"),
    ("B","g2","v1","settled",2,0,"near-observed"),
    ("C","g3","v1","turning",0,0,"other-phase"),
    ("D","g4","v2","settled",0,0,"other-schema"),
)
AMB=(
    ("I","g1","v1","settled",-1,0,"left-token"),
    ("J","g2","v1","settled",1,0,"right-token"),
)

def choose(rows,q,scales,rad,exclude,version,phase):
    if any(x is None for x in q):
        return "missing",None,()
    vals=[]
    for key,group,v,p,x,y,label in rows:
        if (group!=exclude and v==version and p==phase):
            d=sum(Q(delta,scale)**2 for delta,scale in zip((x-q[0],y-q[1]),scales))
            vals.append((d,key,label))
    if not vals:
        return "unsupported",None,()
    m=min(d for d,_,_ in vals)
    champions=tuple(sorted((key,label) for d,key,label in vals if d==m))
    return ("far" if m>rad else "ambiguous" if len({l for _,l in champions})>1
            else "matched"),m,champions

def oracle(rows,q,scales,rad,exclude,version,phase):
    if None in q:
        return "missing",None,()
    a,b=scales
    denominator=(a*b)**2
    ranked=sorted(((b*(x-q[0]))**2+(a*(y-q[1]))**2,key,label)
                  for key,g,v,p,x,y,label in rows if (g!=exclude and v==version and p==phase))
    if not ranked:
        return "unsupported",None,()
    cost=ranked[0][0]
    prefix=tuple((k,l) for d,k,l in ranked if d==cost)
    status="matched" if all(l==prefix[0][1] for _,l in prefix) else "ambiguous"
    return ("far" if cost>rad*denominator else status),Q(cost,denominator),prefix

def check(a,b):
    if a!=b:
        raise SystemExit(f"{a!r} != {b!r}")

def main():
    c=lambda rows=BANK,q=(0,0),s=(1,100),r=4,g=None,v="v1",p="settled":choose(rows,q,s,r,g,v,p)
    check(c(),("matched",Q(2),(("A","near-origin"),)))
    check(c(s=(1,1)),("matched",Q(4),(("B","near-observed"),)))
    check(c(g="g1"),("matched",Q(4),(("B","near-observed"),)))
    check(c(r=1),("far",Q(2),(("A","near-origin"),)))
    check(c(q=(None,0)),("missing",None,()))
    check(c(v="v3"),("unsupported",None,()))
    check(c(p="turning"),("matched",Q(0),(("C","other-phase"),)))
    check(c(rows=AMB),("ambiguous",Q(1),(("I","left-token"),("J","right-token"))))
    same=(AMB[0],AMB[1][:-1]+("left-token",))
    check(c(rows=same),("matched",Q(1),(("I","left-token"),("J","left-token"))))
    n=0
    for rows in (*permutations(BANK),*permutations(AMB)):
        for x,y,s,r,g,v,p in product((None,-1,0,1),(0,100),((1,1),(1,100),(2,50)),
                                       (0,1,4),(None,"g1","g2"),("v1","v2"),("settled","turning")):
            args=(rows,(x,y),s,r,g,v,p)
            check(choose(*args),oracle(*args))
            n+=1
    check(n,22464)
    print("9 anchors; 22464 cases: normalized pass vs independent integer-key ranking")
    print("units change winner; group excludes clone; conflicting ties abstain; no action executed")

if __name__=="__main__":
    main()
