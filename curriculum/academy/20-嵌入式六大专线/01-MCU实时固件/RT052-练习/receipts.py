"""Reconcile fabricated receipts for one abstract work item. No device I/O."""
from dataclasses import dataclass
from itertools import permutations, product
import sys


@dataclass(frozen=True)
class Receipt:
    kind: str
    gen: int
    seq: int
    digest: str
    stage: str
    order: int


R = Receipt("received", 3, 7, "alpha", "intake", 10)
E = Receipt("executed", 3, 7, "alpha", "commit", 12)
EARLY = Receipt("executed", 3, 7, "alpha", "commit", 9)
FAIL = Receipt("failed", 3, 7, "alpha", "commit", 12)
FOREIGN = Receipt("executed", 2, 7, "alpha", "commit", 12)
WRONG = Receipt("executed", 3, 7, "alpha", "intake", 12)
ENC = dict(received="intake", executed="commit", failed="commit")


def eligible(row):
    return (row.gen,row.seq,row.digest)==(3,7,"alpha") and ENC.get(row.kind)==row.stage


def reconcile(rows):
    valid, bad = set(), 0
    for row in rows:
        if eligible(row):
            valid.add(row)
        else:
            bad += 1
    accepts = {x for x in valid if x.kind=="received"}
    endings = valid-accepts
    if len(accepts)>1 or len(endings)>1:
        return "conflict",bad
    if not endings:
        return ("receipt_only" if accepts else "missing"),bad
    if not accepts:
        return "orphan",bad
    end = next(iter(endings))
    if next(iter(accepts)).order>=end.order:
        return "conflict",bad
    return end.kind,bad


def oracle(rows):
    # Classify the witness relationship by set cardinality and possible pairs.
    unique = tuple(dict.fromkeys(rows))
    a = tuple(x for x in unique if eligible(x) and x.kind=="received")
    e = tuple(x for x in unique if eligible(x) and x.kind!="received")
    bad = sum(not eligible(x) for x in rows)
    options = [(x,y) for x,y in product(a,e) if x.order<y.order]
    if len(a)>1 or len(e)>1:
        return "conflict",bad
    if options:
        return options[0][1].kind,bad
    if a:
        return ("conflict" if e else "receipt_only"),bad
    return ("orphan" if e else "missing"),bad


def check(a,b):
    if a!=b:
        raise AssertionError((a,b))


def main():
    samples = [([],("missing",0)),([R],("receipt_only",0)),
               ([E],("orphan",0)),([E,R,E],("executed",0)),
               ([R,EARLY],("conflict",0)),([R,FAIL],("failed",0)),
               ([R,E,FAIL],("conflict",0)),([R,FOREIGN,WRONG],("receipt_only",2))]
    for rows,want in samples:
        check(reconcile(rows),want)
        check(oracle(rows),want)
    n=0
    for h in product((R,E,EARLY,FAIL,FOREIGN,WRONG),repeat=4):
        base = oracle(h)
        for ordered in set(permutations(h)):
            check(reconcile(ordered),base)
            n+=1
    print(f"{len(samples)} fixed; 1296 base tuples; {n} distinct-per-tuple order checks")
    if "report" in sys.argv:
        for _,x in samples:
            print(*x)


if __name__=="__main__":
    main()
