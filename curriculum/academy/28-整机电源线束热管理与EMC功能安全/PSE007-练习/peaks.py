"""Invented desk-mark sequences; no genuine measurement or hardware."""
from fractions import Fraction as F
from itertools import groupby


LIMIT = 5  # Abstract paper criterion; strictly greater than.
MAX_EPOCH_SLOT = 12


def stream(cards):
    groups=[]
    start=None
    for k,x in enumerate(cards+(None,)):
        if x is not None and x>LIMIT:
            if start is None:
                start=k
        elif start is not None:
            groups.append((start,k))
            start=None
    return tuple(groups)


def blocks(cards):
    return tuple((seq[0],seq[-1]+1) for high, run in groupby(
        range(len(cards)),key=lambda k:cards[k] is not None and cards[k]>LIMIT)
        if high for seq in (tuple(run),))


def rank_nearest(values,p):
    if not F(0)<p<=F(1):
        raise ValueError("quantile probability outside contract")
    if not values:
        return None
    target=p*len(values)
    rank=(target.numerator+target.denominator-1)//target.denominator
    return sorted(values)[rank-1]


def measure(cards,epoch="paper-epoch",unit="paper-mark"):
    if epoch!="paper-epoch":
        return "WRONG_EPOCH"
    if unit!="paper-mark":
        return "WRONG_UNIT"
    if len(cards)>MAX_EPOCH_SLOT or any(x is not None and type(x) is not int for x in cards):
        return "INVALID_PAPER_SEQUENCE"
    known=tuple(x for x in cards if x is not None)
    candidates=stream(cards)
    if candidates!=blocks(cards):
        raise RuntimeError("independent segment methods disagree")
    flags=tuple(("left" if a==0 or cards[a-1] is None else "",
                 "right" if b==len(cards) or cards[b] is None else "")
                for a,b in candidates)
    return (len(cards),len(known),max(known,default=None),
            rank_nearest(known,F(3,4)),sum(x>LIMIT for x in known),candidates,flags)


cases=(
    ("clustered-counts",(0,8,8,8,0,0,0,0),"paper-epoch","paper-mark",
     (8,8,8,8,3,((1,4),),(("",""),))),
    ("spaced-same-histogram",(0,8,0,8,0,8,0,0),"paper-epoch","paper-mark",
     (8,8,8,8,3,((1,2),(3,4),(5,6)),(("",""),("",""),("","")))),
    ("missing-breaks-and-censors",(0,8,None,8,0),"paper-epoch","paper-mark",
     (5,4,8,8,2,((1,2),(3,4)),(("","right"),("left","")))),
    ("both-ends-open",(8,5,0,6),"paper-epoch","paper-mark",
     (4,4,8,6,2,((0,1),(3,4)),(("left",""),("","right")))),
    ("threshold-equality",(5,5,0),"paper-epoch","paper-mark",(3,3,5,5,0,(),())),
    ("unknown-is-not-zero",(None,None),"paper-epoch","paper-mark",(2,0,None,None,0,(),())),
    ("bad-epoch",(4,8),"paper-old","paper-mark","WRONG_EPOCH"),
    ("bad-unit",(4,8),"paper-epoch","different-mark","WRONG_UNIT"),
)
for label,cards,epoch,unit,expect in cases:
    got=measure(cards,epoch,unit)
    if got!=expect:
        raise RuntimeError(f"{label}: {got!r} != {expect!r}")
    print(f"{label}: {got}")
