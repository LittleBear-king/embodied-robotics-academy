"""SYNTHETIC ONLY: two paper queues and a deterministic ownership ledger."""
from dataclasses import dataclass,replace
from itertools import product

@dataclass(frozen=True)
class Queue:
    owner: str
    gen: int
    paused: bool = False
    live: tuple = ()
    cap: int = 3


def move(q,kind,actor,gen,item):
    if gen!=q.gen:
        return q,"STALE"
    if actor!=q.owner:
        return q,"OWNER"
    if kind=="push":
        if q.paused: return q,"PAUSED"
        if item in q.live: return q,"DUPLICATE"
        if len(q.live)==q.cap: return q,"FULL"
        return replace(q,live=q.live+(item,)),"PUSHED"
    if kind=="done":
        if not q.live or item!=q.live[0]: return q,"NO_HEAD"
        return replace(q,live=q.live[1:]),"DONE"
    if kind=="pause":
        return replace(q,paused=True),"PAUSED_NOW"
    if kind=="handoff":
        if not q.paused: return q,"ACTIVE"
        if q.live: return q,"PENDING"
        if item==q.owner: return q,"SAME_OWNER"
        if item not in ("A","B"): return q,"TARGET"
        return replace(q,owner=item,gen=q.gen+1,paused=False),"HANDED"
    raise ValueError(kind)


def oracle(q,kind,actor,gen,item):
    if (gen,actor)!=(q.gen,q.owner):
        return "STALE" if gen!=q.gen else "OWNER"
    criteria={
        "push": [(q.paused,"PAUSED"),(item in set(q.live),"DUPLICATE"),
                 (len(q.live)>=q.cap,"FULL"),(True,"PUSHED")],
        "done": [(q.live[:1]!=(item,),"NO_HEAD"),(True,"DONE")],
        "pause":[(True,"PAUSED_NOW")],
        "handoff":[(not q.paused,"ACTIVE"),(bool(q.live),"PENDING"),
                   (item==q.owner,"SAME_OWNER"),(item not in ("A","B"),"TARGET"),
                   (True,"HANDED")],
    }
    return next(word for condition,word in criteria[kind] if condition)


EVENTS=(
    (0,"push","A",1,"a"),(1,"push","B",1,"b"),(0,"push","B",1,"x"),
    (0,"handoff","A",1,"B"),(0,"pause","A",1,""),
    (0,"push","A",1,"c"),(0,"handoff","A",1,"B"),(1,"done","B",1,"b"),
    (0,"done","A",1,"a"),(0,"handoff","A",1,"B"),
    (0,"push","A",1,"x"),(0,"push","A",2,"x"),(0,"push","B",2,"c"),
)


def check(got,want):
    if got!=want: raise AssertionError((got,want))


def main():
    qs=[Queue("A",1),Queue("B",1)]
    rows=[]
    pushes=done=0
    for tick,(i,op,actor,gen,item) in enumerate(EVENTS):
        q,out=move(qs[i],op,actor,gen,item)
        check(out,oracle(qs[i],op,actor,gen,item))
        qs[i]=q
        pushes+=int(out=="PUSHED")
        done+=int(out=="DONE")
        check(pushes,done+sum(len(x.live) for x in qs))
        rows.append((tick,i,op,actor,gen,item,out,tuple(qs)))
    fixed=[
        ([r[6] for r in rows],["PUSHED","PUSHED","OWNER","ACTIVE","PAUSED_NOW",
          "PAUSED","PENDING","DONE","DONE","HANDED","STALE","OWNER","PUSHED"]),
        (qs,[Queue("B",2,live=("c",)),Queue("B",1)]),
        ((pushes,done),(3,2)),
        (move(Queue("A",1,live=("a","b","c")),"push","A",1,"x")[1],"FULL"),
        (move(Queue("A",1,live=("a",)),"push","A",1,"a")[1],"DUPLICATE"),
        (move(Queue("A",1,live=("a","b")),"done","A",1,"b")[1],"NO_HEAD"),
        (move(Queue("A",1,True),"handoff","A",1,"A")[1],"SAME_OWNER"),
        (move(Queue("A",1,True),"handoff","A",1,"x")[1],"TARGET"),
    ]
    for got,want in fixed: check(got,want)
    n=0
    for owner,paused,live,op,actor,gen,item in product(
        ("A","B"),(False,True),((),("a",),("a","b"),("a","b","c")),
        ("push","done","pause","handoff"),("A","B"),(0,1,2),("A","B","a","b","x")):
        q=Queue(owner,1,paused,live)
        p,out=move(q,op,actor,gen,item)
        check(out,oracle(q,op,actor,gen,item))
        check(len(p.live)-len(q.live),int(out=="PUSHED")-int(out=="DONE"))
        if out not in ("PUSHED","DONE","PAUSED_NOW","HANDED"):
            check(p,q)
        n+=1
    check(n,1920)
    print("SYNTHETIC ONLY: per-queue owner/generation ledger")
    for r in rows: print(r)
    print("accepted/completed/pending:",pushes,done,sum(len(q.live) for q in qs))
    print(f"{len(fixed)} fixed + {n} independent policy contrasts passed")


if __name__=="__main__":
    main()
