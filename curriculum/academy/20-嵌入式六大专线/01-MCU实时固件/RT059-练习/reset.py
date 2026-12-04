"""Paper eligibility tags, no real outputs, I/O, hardware, or boot actions."""
from itertools import product
import sys


def replay(history):
    generation=1
    gates=set()
    decisions=[]
    for action,g in history:
        if action=="reset":
            if g<=generation:
                decisions.append("bad-reset")
            else:
                generation=g
                gates.clear()
                decisions.append("inhibited")
        elif g!=generation:
            decisions.append("stale")
        elif action=="recover":
            gates.add("recover")
            decisions.append("recovered")
        elif action=="permit":
            if "recover" not in gates:
                decisions.append("permit-denied")
            else:
                gates.add("permit")
                decisions.append("permitted")
        else:
            decisions.append("eligible" if gates=={"recover","permit"} else "blocked")
    return decisions


def prefix(h):
    action,g=h[-1]
    prev=h[:-1]
    epoch=max([1]+[e for a,e in prev if a=="reset"])
    if action=="reset":
        return "inhibited" if g>epoch else "bad-reset"
    if g!=epoch:
        return "stale"
    if action=="recover":
        return "recovered"
    origin=next((i for i,x in enumerate(prev) if x==("reset",epoch) and epoch>1),-1)
    origins=[i for i in range(origin+1,len(prev)) if prev[i]==("recover",epoch)]
    if action=="permit":
        return "permitted" if origins else "permit-denied"
    permitted=bool(origins) and ("permit",epoch) in prev[origins[0]+1:]
    return "eligible" if permitted else "blocked"


def ref(h):
    return [prefix(h[:i+1]) for i in range(len(h))]


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    r1=("recover",1)
    p1=("permit",1)
    c1=("request",1)
    r2=("recover",2)
    p2=("permit",2)
    c2=("request",2)
    boot=("reset",2)
    fixed=(
        ([r1,p1,c1,boot,c1,c2],["recovered","permitted","eligible","inhibited","stale","blocked"]),
        ([boot,p2,r2,c2,p2,c2],["inhibited","permit-denied","recovered","blocked","permitted","eligible"]),
        ([boot,r1,p1,("reset",1),c2],["inhibited","stale","stale","bad-reset","blocked"]),
    )
    for h,w in fixed:
        check(replay(h),w)
        check(ref(h),w)
    n=0
    for h in product((r1,p1,c1,r2,p2,c2,boot,("reset",1)),repeat=5):
        check(replay(h),ref(h))
        n+=1
    print(f"3 fixed cases; {n} independent histories")
    if "report" in sys.argv:
        for _,w in fixed:
            print(*w)


if __name__=="__main__":
    main()
