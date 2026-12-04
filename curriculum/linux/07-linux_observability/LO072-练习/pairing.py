"""Synthetic finite evidence join; never reads USB or instrumented data."""
import argparse
from itertools import permutations

# Strict key: fictional epoch, direction, endpoint label, lifetimed token.
OLD=("old","out","p","a")
NEW=("new","out","p","a")
B=("new","out","p","b")
C=("new","out","p","c")
D=("new","in","q","d")
E=("new","out","p","e")
WRONG=("new","in","p","c")
ORPHAN=("new","out","z","o")
# Kind, key, event tick, status, length, captured units (completion only).
S=(("S",OLD,1,"admitted",4,0),("S",NEW,3,"admitted",4,0),
   ("S",B,3,"admitted",2,0),("S",C,4,"admitted",3,0),
   ("S",D,4,"admitted",5,0),("S",E,4,"admitted",2,0))
F=(("C",OLD,2,"ok",3,3),("C",NEW,5,"ok",4,4),("C",B,5,"error",0,0),
   ("C",D,6,"ok",3,2),("C",E,6,"ok",2,2),("C",E,6,"error",0,0),
   ("C",WRONG,6,"ok",3,3),("C",ORPHAN,6,"ok",1,1))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def reconcile(rows):
    submits={key: (tick,n) for role,key,tick,status,n,captured in rows if role=="S"}
    require(len(submits)==sum(role=="S" for role,*_ in rows))
    known={key:set() for key in submits}
    orphans=set()
    for role,key,tick,status,n,captured in rows:
        if role=="C":
            if key not in known:
                orphans.add(key)
            else:
                known[key].add((tick,status,n,captured))
    out={}
    for key, events in known.items():
        if not events:
            out[key]=("pending",None,None)
        elif len(events)!=1:
            out[key]=("conflict",None,None)
        else:
            tick,status,n,captured=next(iter(events))
            start,asked=submits[key]
            if tick<start or not 0<=captured<=n<=asked:
                out[key]=("inconsistent",None,None)
            else:
                out[key]=(status,n,captured)
    return out,orphans


def run():
    out,orphans=reconcile(S+F+(F[0],))
    require(out=={OLD:("ok",3,3),NEW:("ok",4,4),B:("error",0,0),
                  C:("pending",None,None),D:("ok",3,2),E:("conflict",None,None)})
    require(orphans=={WRONG,ORPHAN})
    require(sum(v[1] for v in out.values() if v[1] is not None)==10)
    require(sum(v[2] for v in out.values() if v[2] is not None)==9)
    require(reconcile((S[0],("C",OLD,0,"ok",1,1)))[0][OLD][0]=="inconsistent")
    require(reconcile((S[0],("C",OLD,2,"ok",5,5)))[0][OLD][0]=="inconsistent")
    seen=0
    mini=(S[0],S[1],F[0],F[1],F[0],F[6])
    for ordered in permutations(mini):
        result, extras=reconcile(ordered)
        require(result=={OLD:("ok",3,3),NEW:("ok",4,4)} and extras=={WRONG})
        seen+=1
    require(seen==720)
    return "LO072 offline: 6 submissions; paired=4 pending=1 conflict=1 orphan=2; actual=10 captured=9; token reuse separated and duplicate collapsed; replay orders=720"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
