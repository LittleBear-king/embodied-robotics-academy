from fractions import Fraction as F
from itertools import product

NAMES = ("root", "clock", "observation", "action", "endpoint")
USES = {"imitation": (0,1,2,3), "outcome": (0,1,2,4), "paired": (0,1,2,3,4)}

def review(row, purpose):
    need = USES[purpose]
    failed = tuple(NAMES[i] for i in need if row[i]=="F")
    unknown = tuple(NAMES[i] for i in need if row[i]=="?")
    return ("reject" if failed else "hold" if unknown else "eligible",failed,unknown)

def truth_witness(row, purpose):
    i0,i1,i2,i3,i4 = row
    if purpose == "imitation":
        required = (i0,i1,i2,i3)
    elif purpose == "outcome":
        required = (i0,i1,i2,i4)
    else:
        required = row
    worlds = list(product(*((False,True) if x=="?" else (x=="P",) for x in required)))
    vals = {all(w) for w in worlds}
    return {frozenset((True,)):"eligible",
            frozenset((False,)):"reject",frozenset((False,True)):"hold"}[frozenset(vals)]

def agreement(pairs):
    items = [p for p in pairs if "?" not in p]
    if not items:
        return (0,None,None)
    a,b = zip(*items)
    n = len(items)
    observed = F(sum(x==y for x,y in items),n)
    expected = F(sum(a.count(k)*b.count(k) for k in ("P","F")),n*n)
    return n,observed,None if expected == 1 else (observed-expected)/(1-expected)

def agreement_witness(pairs):
    a = [(i,x,y) for i,(x,y) in enumerate(pairs) if x in "PF" and y in "PF"]
    n=len(a)
    if not n:
        return 0,None,None
    obs = sum(x==y for _,x,y in a)
    expected = sum(x==y for _,x,_ in a for _,_,y in a)
    return n,F(obs,n),None if n*n==expected else F(obs*n-expected,n*n-expected)

def require(ok, why):
    if not ok:
        raise SystemExit(why)

def main():
    anchors = (
        ("PPPP?", "imitation", ("eligible",(),())),
        ("PPPP?", "outcome", ("hold",(),("endpoint",))),
        ("PPPFP", "outcome", ("eligible",(),())),
        ("PPPFP", "paired", ("reject",("action",),())),
        ("F?PPP", "paired", ("reject",("root",),("clock",))),
        ("PPPPP", "paired", ("eligible",(),()))
    )
    for row,purpose,expected in anchors:
        require(review(row,purpose)==expected,"manual gate")
    n = 0
    for row in product("PF?",repeat=5):
        for p in USES:
            require(review(row,p)[0]==truth_witness(row,p),"gate witness")
            n+=1
    demo = tuple(map(tuple,["PP"]*5+["PF","FP","FF","P?","?F"]))
    require(agreement(demo)==(8,F(3,4),F(1,3)), "panel anchor")
    k=0
    for m in range(6):
        for flat in product("PF?",repeat=2*m):
            case = tuple(zip(flat[::2],flat[1::2]))
            require(agreement(case)==agreement_witness(case),"agreement witness")
            k+=1
    require(agreement((("P","P"),)*3)==(3,F(1),None), "undefined kappa")
    print("gates",n,"nominal-panel cases",k)
    print("dual decisions",*agreement(demo),"total",len(demo),"abstentions",2)
    print("pair eligibility differs with use; reject retains unknown; agreement does not prove truth")
if __name__=="__main__":
    main()
