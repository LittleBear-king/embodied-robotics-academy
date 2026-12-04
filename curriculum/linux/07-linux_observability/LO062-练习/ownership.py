"""Fabricated mappings only. Does not read memory statistics."""
import argparse
from fractions import Fraction
from itertools import product

NAMES = ("A", "B", "C")
BEFORE = (("L1","ABC"), ("L2","AB"), ("x","A"), ("y","B"), ("z","C"))
COPY = (("L1","ABC"), ("L2","B"), ("n","A"), ("x","A"), ("y","B"), ("z","C"))
EXIT = (("L1","AB"), ("L2","B"), ("n","A"), ("x","A"), ("y","B"))


def require(ok):
    if not ok:
        raise RuntimeError("synthetic check failed")


def account(frames):
    return tuple((sum(p in holders for _, holders in frames),
        sum((Fraction(1,len(holders)) for _, holders in frames if p in holders), Fraction()))
        for p in NAMES)


def run():
    a,b,c = map(account, (BEFORE,COPY,EXIT))
    require(a==((3,Fraction(11,6)),(3,Fraction(11,6)),(2,Fraction(4,3))))
    require(b==((3,Fraction(7,3)),(3,Fraction(7,3)),(2,Fraction(4,3))))
    require(c==((3,Fraction(5,2)),(3,Fraction(5,2)),(0,0)))
    require(tuple(sum(row[1] for row in cells) for cells in (a,b,c)) == (5,6,5))
    require(sum(t[1] for t in a[:2]) == Fraction(11,3))
    require(len({f for f, users in BEFORE if set(users)&set("AB")})==4)
    count=0
    holder_sets=("A","B","C","AB","AC","BC","ABC")
    for holders in product(holder_sets,repeat=3):
        frames=tuple(enumerate(holders))
        totals=account(frames)
        # Give each object six credit tokens: exact for 1, 2 or 3 holders.
        tokens=[p for users in holders for p in users for _ in range(6//len(users))]
        for p, row in zip(NAMES,totals):
            expected=(sum(any(w==p for w in users) for users in holders), Fraction(tokens.count(p),6))
            require(expected==row)
        require(sum(row[1] for row in totals)==len(frames))
        count+=1
    require(count==343)
    return "LO062 offline: RSS totals 8/8/6; unique and PSS totals 5/6/5; AB subset PSS=11/3 vs covered frames=4; grid=343"


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",action="store_true",required=True)
    p.parse_args()
    print(run())
