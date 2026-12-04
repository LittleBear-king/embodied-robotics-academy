"""Paper fault classes supplied by cards; never inferred from actual I/O."""
import argparse
from itertools import product

# Synthetic card identity, class evidence, elapsed slots, independent service ID.
A = (("a0","minor",2,None), ("a1","minor",3,None),
     ("a2","major",5,"a-op"), ("a3","major",4,"a-op"))
B = (("b0","minor",6,None), ("b1","minor",2,None),
     ("b2","major",2,"b-op1"), ("b3","major",3,"b-op2"))
UNRESOLVED = (("x0","pending",None,None), ("x1","failed",None,None),
              ("x2","unknown",4,None))
TAGS = ("minor","major","pending","failed","unknown")


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def counts(rows):
    return tuple(sum(row[1]==tag for row in rows) for tag in TAGS)


def durations(rows):
    return tuple(sum(n for _, klass, n, _ in rows if klass==tag) for tag in TAGS[:2])


def run():
    require(counts(A)==counts(B)==(2,2,0,0,0))
    require(durations(A)==(5,9) and durations(B)==(8,5))
    require(tuple(len({op for _,_,_,op in rows if op is not None}) for rows in (A,B)) == (1,2))
    require(counts(A+B+UNRESOLVED)==(4,4,1,1,1))
    require(max(n for _,tag,n,_ in B if tag=="minor") > max(n for _,tag,n,_ in B if tag=="major"))
    n=0
    for labels in product(TAGS,repeat=4):
        rows=tuple((i,tag,None,None) for i,tag in enumerate(labels))
        observed=counts(rows)
        partitions={tag:{i for i,t in enumerate(labels) if t==tag} for tag in TAGS}
        require(observed==tuple(len(partitions[tag]) for tag in TAGS))
        require(sum(observed)==len(set.union(*partitions.values()))==4)
        n+=1
    require(n==625)
    return "LO063 offline: minor/major counts A=B=2/2; elapsed minor=5/8 major=9/5; independent service IDs=1/2; other=pending/failed/unknown 1/1/1; grid=625"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    print(run())
