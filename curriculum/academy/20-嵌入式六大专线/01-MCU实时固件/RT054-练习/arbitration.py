"""Abstract startup arbitration; no device, API, timer, or worker operations."""
from itertools import combinations, permutations, product
import sys

EVENTS=("prepare","ask","cancel","commit")
REQUIRED={("prepare","commit"),("ask","cancel")}


def decide(order):
    prepared=asked=False
    result="unresolved"
    outcomes=0
    for kind in order:
        if result!="unresolved":
            continue
        if kind=="prepare":
            prepared=True
        elif kind=="ask":
            asked=True
        elif kind=="cancel" and asked:
            result="cancelled"
            outcomes+=1
        elif kind=="commit" and prepared:
            result="started"
            outcomes+=1
    return result,outcomes


def with_constraints(edges):
    options=set()
    for order in permutations(EVENTS):
        positions={e:i for i,e in enumerate(order)}
        if all(positions[a]<positions[b] for a,b in edges):
            options.add(decide(order)[0])
    return options or {"conflict"}


def closure(edges):
    reachable={x:{y for a,y in edges if a==x} for x in EVENTS}
    for via in EVENTS:
        for begin in EVENTS:
            if via in reachable[begin]:
                reachable[begin].update(reachable[via])
    if any(x in reachable[x] for x in EVENTS):
        return {"conflict"}
    if "commit" in reachable["cancel"]:
        return {"cancelled"}
    if "cancel" in reachable["commit"]:
        return {"started"}
    return {"cancelled","started"}


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    pairs=tuple(combinations(EVENTS,2))
    samples=[(REQUIRED,{"cancelled","started"}),
             (REQUIRED|{("ask","commit"),("commit","cancel")},{"started"}),
             (REQUIRED|{("cancel","commit")},{"cancelled"}),
             (REQUIRED|{("cancel","commit"),("commit","cancel")},{"conflict"})]
    check(decide(("ask","commit","cancel")),("cancelled",1))
    check(decide(("prepare","commit","ask","cancel")),("started",1))
    check(decide(("prepare","ask")),("unresolved",0))
    for edges,want in samples:
        check(with_constraints(edges),want)
        check(closure(edges),want)
    count=0
    for choices in product((0,1,-1),repeat=len(pairs)):
        edges=REQUIRED|{pair[::sign] for pair,sign in zip(pairs,choices) if sign}
        check(with_constraints(edges),closure(edges))
        count+=1
    print(f"4 fixed constraint sets, 3 ordered prefixes; {count} independent graphs")
    if "report" in sys.argv:
        for edges,_ in samples:
            print("|".join(sorted(closure(edges))))


if __name__=="__main__":
    main()
