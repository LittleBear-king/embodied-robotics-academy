"""SYNTHETIC ONLY: static evidence, no packets, clocks, devices or system I/O."""
from collections import Counter
from dataclasses import dataclass, replace
from itertools import product

PLAN=tuple(range(6))
PATHS={
    "ring_loss":("ring_drop","ring_drop","done","done","pending","unknown"),
    "stack_loss":("backlog_drop","backlog_drop","done","done","pending","unknown"),
    "clean":("done","done","done","done","pending","unknown"),
}
IRQ=(2,1)
SOFT=(3,2)
CPU_WORK=(3,2)
KIND=("ring_drop","backlog_drop","done","pending","unknown")

@dataclass(frozen=True)
class Row:
    run: str
    item: int
    kind: str
    cut: int = 8
    generation: int = 1


def data(name):
    return tuple(Row(name,item,s) for item,s in zip(PLAN,PATHS[name]))


def assess(name, rows):
    if any((r.run,r.cut,r.generation)!=(name,8,1) for r in rows):
        return "IDENTITY"
    ids=[r.item for r in rows]
    if len(ids)!=len(set(ids)):
        return "DUPLICATE"
    if set(ids)!=set(PLAN):
        return "COVERAGE"
    if any(r.kind not in KIND for r in rows):
        return "STATE"
    c=Counter(r.kind for r in rows)
    table=tuple(c[k] for k in KIND)
    # Only unknown can hide loss before the common cut. Explicit pending is not loss.
    lower=table[0]+table[1]
    return table,(lower,lower+table[4])


def oracle(states):
    ledger={k:set() for k in KIND}
    for i,s in enumerate(states):
        ledger[s].add(i)
    loss=ledger["ring_drop"]|ledger["backlog_drop"]
    return tuple(len(ledger[k]) for k in KIND),(len(loss),len(loss|ledger["unknown"]))


def check(got,want):
    if got!=want:
        raise AssertionError((got,want))


def main():
    rows=data("ring_loss")
    f=[
        (assess("ring_loss",rows),((2,0,2,1,1),(2,3))),
        (assess("stack_loss",data("stack_loss")),((0,2,2,1,1),(2,3))),
        (assess("clean",data("clean")),((0,0,4,1,1),(0,1))),
        (assess("ring_loss",tuple(reversed(rows))),assess("ring_loss",rows)),
        (assess("ring_loss",rows[:-1]),"COVERAGE"),
        (assess("ring_loss",rows+rows[-1:]),"DUPLICATE"),
        (assess("ring_loss",rows[:-1]+(replace(rows[-1],generation=2),)),"IDENTITY"),
        (assess("ring_loss",rows[:-1]+(replace(rows[-1],cut=7),)),"IDENTITY"),
        (assess("ring_loss",rows[:-1]+(replace(rows[-1],run="stack_loss"),)),"IDENTITY"),
        (assess("ring_loss",rows[:-1]+(replace(rows[-1],kind="fake"),)),"STATE"),
    ]
    for g,w in f:
        check(g,w)
    n=0
    for states in product(KIND,repeat=len(PLAN)):
        sample=tuple(Row("grid",i,s) for i,s in zip(PLAN,states))
        check(assess("grid",sample),oracle(states))
        n+=1
    check(n,15625)
    print("SYNTHETIC ONLY: IRQ",IRQ,"NET_RX invocations",SOFT,"paper CPU work",CPU_WORK)
    print("stage table order: ring drop, backlog drop, done, pending, unknown; loss interval")
    for name in PATHS:
        print(name)
        for r in data(name):
            print(r.item,r.kind,r.cut,r.generation)
        print("result",assess(name,data(name)))
    print("omitted terminal row:",assess("ring_loss",rows[:-1]))
    print(f"{len(f)} fixed + {n} independent label contrasts passed")


if __name__=="__main__":
    main()
