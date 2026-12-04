"""Pure fictional receipt evidence; never reads or writes any network."""
import argparse
from itertools import product

# Identity, emission proof, target reception proof, app record, settled deadline.
CARDS=(
    ("A",True,True,True,True),
    ("B",True,False,None,True),
    ("C",False,None,None,True),
    ("D",True,True,False,True),
    ("E",True,None,None,True),
    ("F",True,None,None,False),
    ("G",None,None,True,True),
)
WORLDS=[(e,r,a) for e,r,a in product((False,True),repeat=3) if a<=r<=e]


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def classified(e,r,a,closed):
    worlds=[w for w in WORLDS if all(v is None or v==k for v,k in zip((e,r,a),w))]
    if not worlds:
        return "conflict"
    if all(w[2] for w in worlds):
        return "delivered"
    if all(not w[0] for w in worlds):
        return "not-issued"
    if not closed:
        return "pending"
    if all(w[0] and not w[1] for w in worlds):
        return "receiver-gap"
    if all(w[1] and not w[2] for w in worlds):
        return "app-gap"
    return "unknown"


def independent(e,r,a,closed):
    whole={
      (False,False,False):"not-issued",(True,False,False):"receiver-gap",
      (True,True,False):"app-gap",(True,True,True):"delivered",
    }
    possible={kind for w,kind in whole.items() if all(x is None or x==y for x,y in zip((e,r,a),w))}
    if not possible:
        return "conflict"
    if possible=={"not-issued"} or possible=={"delivered"}:
        return next(iter(possible))
    if not closed:
        return "pending"
    return next(iter(possible)) if len(possible)==1 else "unknown"


def run():
    observed=tuple(classified(*row[1:]) for row in CARDS)
    require(observed==("delivered","receiver-gap","not-issued","app-gap","unknown","pending","delivered"))
    require(classified(False,None,True,True)=="conflict")
    require(classified(True,None,False,True)=="unknown")
    count=0
    for e,r,a,closed in product((None,False,True),(None,False,True),(None,False,True),(False,True)):
        require(classified(e,r,a,closed)==independent(e,r,a,closed))
        count+=1
    require(count==54)
    return "LO076 offline: seven cards delivered=2 receiver-gap=1 not-issued=1 app-gap=1 unknown=1 pending=1; no silent host-to-link inference; grid=54"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
