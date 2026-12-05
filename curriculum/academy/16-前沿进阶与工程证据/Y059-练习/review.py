from itertools import product

CHECKS=("origin","schema","timing","meaning","scope")
RANK={"P":0,"?":1,"F":2}
TERMS=("paper-eligible","held","rejected")

def fast(row):
    missing=tuple(k for k in CHECKS if row[k]=="?")
    failed=tuple(k for k in CHECKS if row[k]=="F")
    return TERMS[max((RANK[v] for v in row.values()),default=0)],failed,missing

def witness(row):
    outcomes=set()
    for world in product(*((False,True) if row[k]=="?" else (row[k]=="P",) for k in CHECKS)):
        outcomes.add(all(world))
    return {frozenset((False,)):"rejected",frozenset((False,True)):"held",
            frozenset((True,)):"paper-eligible"}[frozenset(outcomes)]

def envelope(x,d,lo,hi):
    left=x[0]+d[0]
    right=x[1]+d[1]
    if right<lo or left>hi:return "F"
    return "P" if lo<=left and right<=hi else "?"

def enumerated(x,d,lo,hi):
    statuses={lo<=q+r<=hi for q in range(x[0],x[1]+1) for r in range(d[0],d[1]+1)}
    return {frozenset((False,)):"F",frozenset((True,False)):"?",frozenset((True,)):"P"}[frozenset(statuses)]

def require(ok,why):
    if not ok: raise SystemExit(why)

def main():
    a=dict(zip(CHECKS,"PP?FP"))
    require(fast(a)==("rejected",("meaning",),("timing",)),"both reasons retained")
    anchors=(envelope((1,2),(0,1),0,3),envelope((2,3),(0,1),0,3),envelope((4,5),(0,1),0,3))
    require(anchors==("P","?","F"),"manual envelope anchors")
    n=0
    for items in product("PF?",repeat=len(CHECKS)):
        row=dict(zip(CHECKS,items))
        require(fast(row)[0]==witness(row),"independent conjunction")
        n+=1
    m=0
    iv=tuple((a,b) for a,b in product(range(-3,4),repeat=2) if a<=b)
    for x,d,z in product(iv,repeat=3):
        require(envelope(x,d,*z)==enumerated(x,d,*z),"independent point witness")
        m+=1
    print("abstract envelope anchors",anchors,"fails and unknowns distinct")
    print("independent status worlds",n,"and interval cases",m)
    print("paper eligibility only; no action transport or real systems")
if __name__=="__main__":
    main()
