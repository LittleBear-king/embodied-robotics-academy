"""Only invented file identities and lower-layer accounting units."""
import argparse
from itertools import product

# Event identity, units, exact associated objects or service-level evidence class.
ROWS = (("e1",8,("old",)), ("e2",6,("new",)), ("e3",10,("old","new")),
        ("e4",4,()), ("e5",2,("filesystem",)))
KINDS = (("old",),("new",),("old","new"),(),("filesystem",))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def buckets(rows):
    require(len({eid for eid,_,_ in rows})==len(rows))
    return tuple(sum(amount for _,amount,targets in rows if targets==kind) for kind in KINDS)


def run():
    totals=buckets(ROWS)
    require(totals==(8,6,10,4,2) and sum(totals)==30)
    old={eid: amount for eid,amount,targets in ROWS if "old" in targets}
    new={eid: amount for eid,amount,targets in ROWS if "new" in targets}
    require((sum(old.values()),sum(new.values()),sum((old|new).values()))==(18,16,24))
    worlds=[(8+a+b, 6+(10-a)+c,4-b-c) for a in range(11)
            for b in range(5) for c in range(5-b)]
    require(len(worlds)==165)
    require(all(sum(row)==28 for row in worlds))
    require((min(x for x,_,_ in worlds),max(x for x,_,_ in worlds))==(8,22))
    require((min(y for _,y,_ in worlds),max(y for _,y,_ in worlds))==(6,20))
    require((22,20,0) not in worlds)
    n=0
    for labels in product(KINDS,repeat=4):
        rows=tuple((i,1,kind) for i,kind in enumerate(labels))
        independent=tuple(len({i for i,v in enumerate(labels) if v==kind}) for kind in KINDS)
        require(buckets(rows)==independent and sum(independent)==4)
        n+=1
    require(n==625)
    return "LO067 offline: 30 units; exact old/new=8/6 joint=10 unknown=4 filesystem=2; coverage=18/16 union=24; allocation bounds old=[8,22] new=[6,20]; grid=625 worlds=165"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    print(run())
