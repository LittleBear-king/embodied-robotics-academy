from fractions import Fraction as F
from itertools import combinations, product

def overlap(a,b):
    return max(0,min(a[1],b[1])-max(a[0],b[0]))

def expand(a,b):
    return len(set(range(*a)) & set(range(*b)))

def components(n, edges):
    p=list(range(n))
    def root(i):
        while p[i]!=i:
            i=p[i]
        return i
    for a,b in edges:
        p[root(a)]=root(b)
    return {tuple(i for i in range(n) if root(i)==j) for j in {root(i) for i in range(n)}}

def graph_witness(n,edges):
    answer=set()
    for k in range(n):
        s={k}
        while True:
            t=s | {b for a,b in edges if a in s} | {a for a,b in edges if b in s}
            if t==s:
                break
            s=t
        answer.add(tuple(sorted(s)))
    return answer

def status(x,y):
    # Namespace belongs to a verified completeness contract in this toy.
    xr, xi = x
    yr, yi = y
    if xr is None or yr is None:
        return "unresolved"
    if xr!=yr:
        return "different-root-under-contract"
    return "same-root-overlap" if overlap(xi,yi) else "same-root-disjoint"

def require(ok,why):
    if not ok: raise SystemExit(why)

def main():
    # The row says (root, underlying support in original half-open slots).
    a=("a",(0,6))
    b=("a",(4,9))
    c=("a",(9,12))
    d=("b",(4,9))
    e=(None,(4,9))
    anchors=[status(a,x) for x in (b,c,d,e)]
    require(anchors==["same-root-overlap","same-root-disjoint",
                       "different-root-under-contract","unresolved"],"paper join")
    require(overlap(a[1],b[1])==2 and overlap(b[1],c[1])==0,"paper overlaps")
    require(overlap((2,4),(4,6))==0 and overlap((0,6),(4,8))==2,"receptive fields")
    require(components(4,((0,1),(1,2)))=={(0,1,2),(3,)},"bridge")
    count=0
    iv=list(combinations(range(13),2))
    for x,y in product(iv,repeat=2):
        require(overlap(x,y)==expand(x,y),"interval witness")
        count+=1
    graphs=0
    for n in range(1,6):
        ej=list(combinations(range(n),2))
        for mask in product((0,1),repeat=len(ej)):
            edges=tuple(e for e,m in zip(ej,mask) if m)
            require(components(n,edges)==graph_witness(n,edges),"graph witness")
            graphs+=1
    cross=sum(1 for tickets in product((0,1),repeat=4)
              if 0 in tickets and 1 in tickets)
    require(F(cross,16)==F(7,8),"coin cross")
    print("anchors",*anchors)
    print("overlap 2; touching 0; nominal touching footprint overlap 2")
    print("independent",count,"interval pairs",graphs,"graphs; fair four-clip crossover",F(cross,16))
if __name__=="__main__":
    main()
