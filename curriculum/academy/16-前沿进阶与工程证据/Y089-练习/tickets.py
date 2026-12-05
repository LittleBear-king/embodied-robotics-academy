"""Paper-only permission-shaped arithmetic; no real authority or side effect."""
from itertools import combinations,product

def subsets(items):
    return tuple(frozenset(s) for n in range(len(items)+1) for s in combinations(items,n))

def annotation(ticket,card):
    basis, reviewer, use, fields, active=ticket
    version,to,goal,shown,current=card
    if not(active and current):
        return "hold"
    if (basis,reviewer,use)!=(version,to,goal) or not shown<=fields:
        return "mismatch"
    return "paper-match"

def finite_world(ticket):
    version,reviewer,use,fields,active=ticket
    return frozenset((version,reviewer,use,part,True)
                     for part in subsets(tuple(sorted(fields))) if active)

def main():
    fields=subsets(("x","y","z"))
    labels=tuple(product(range(2),repeat=3))
    n=0
    for (v,r,u),f,a in product(labels,fields,(False,True)):
        ticket=(v,r,u,f,a)
        allowed=finite_world(ticket)
        for (x,y,z),g,c in product(labels,fields,(False,True)):
            card=(x,y,z,g,c)
            s=annotation(ticket,card)
            expected="hold" if not (a and c) else ("paper-match" if card in allowed else "mismatch")
            if s!=expected:
                raise SystemExit((ticket,card,s))
            n+=1
    t=(0,0,0,frozenset(("x","y")),True)
    rows=((0,0,0,frozenset(("x",)),True),
          (0,1,0,frozenset(("x",)),True),
          (1,0,0,frozenset(("x",)),True),
          (0,0,0,frozenset(("x","z")),True),
          (0,0,0,frozenset(("x",)),False))
    out=tuple(annotation(t,c) for c in rows)
    if out!=("paper-match","mismatch","mismatch","mismatch","hold"):
        raise SystemExit(out)
    print("paper_only="+",".join(out))
    print(f"independent_ticket_queries={n}")

if __name__=="__main__":
    main()
