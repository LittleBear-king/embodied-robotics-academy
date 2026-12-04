"""Paper dependency graph and recovery evidence only; no action/I/O is performed."""
from itertools import permutations, product
import sys

PORTIONS=("reserve","draft","index","publish")
EDGES=(("reserve","draft"),("reserve","index"),
       ("draft","publish"),("index","publish"))


def replay(known, failures):
    active={p for p,x in zip(PORTIONS,known) if x=="done"}
    if "unknown" in known:
        return "need-evidence",(),()
    if any(b in active and a not in active for a,b in EDGES):
        return "invalid-history",(),()
    plan=[]
    remaining=set(active)
    while remaining:
        possible=[p for p in reversed(PORTIONS) if p in remaining
                  and not any(a==p and b in remaining for a,b in EDGES)]
        p=possible[0]
        plan.append(p)
        if p in failures:
            return "cleanup-failed",tuple(plan),tuple(sorted(remaining))
        remaining.remove(p)
    return "restored",tuple(plan),()


def oracle(known, failures):
    if "unknown" in known:
        return "need-evidence",(),()
    active=tuple(p for p,x in zip(PORTIONS,known) if x=="done")
    orders=[]
    for order in permutations(active):
        ranks={p:i for i,p in enumerate(order)}
        if all(b not in ranks or (a in ranks and ranks[b] < ranks[a]) for a,b in EDGES):
            orders.append(order)
    if not orders:
        return "invalid-history",(),()
    plan=max(orders,key=lambda order: tuple(PORTIONS.index(x) for x in order))
    cut=next((i for i,x in enumerate(plan) if x in failures),len(plan))
    if cut<len(plan):
        return "cleanup-failed",plan[:cut+1],tuple(sorted(plan[cut:]))
    return "restored",plan,()


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    a=("done","done","done","absent")
    b=("done","done","done","done")
    fixed=(
        (a,set(),("restored",("index","draft","reserve"),())),
        (b,{"draft"},("cleanup-failed",("publish","index","draft"),("draft","reserve"))),
        (("done","unknown","absent","absent"),set(),("need-evidence",(),())),
        (("absent","done","absent","absent"),set(),("invalid-history",(),())),
        (("absent",)*4,set(),("restored",(),())),
    )
    for known,fail,want in fixed:
        check(replay(known,fail),want)
        check(oracle(known,fail),want)
    n=0
    for k,f in product(product(("done","absent","unknown"),repeat=4),
                       product((True,False),repeat=4)):
        failed={p for p,x in zip(PORTIONS,f) if x}
        check(replay(k,failed),oracle(k,failed))
        n+=1
    print(f"{len(fixed)} fixed cases; {n} independent plans")
    if "report" in sys.argv:
        for _,_,want in fixed:
            print(*want)

if __name__=="__main__":
    main()
