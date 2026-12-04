"""Toy mixed-input acceptance from fictional rows; no I/O."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Sample:
    ids: tuple | None
    raw: int | None
    period: tuple
    sync: tuple
    coverage: bool | None
    receipt: int | None


def baseline():
    return Sample(("x","x"),7,(14,2,1,15),(5,5),True,12)


def assess(item):
    bad, unknown = [], []

    def gate(name, state):
        if state is False:
            bad.append(name)
        elif state is None:
            unknown.append(name)

    gate("shape", None if item.ids is None else item.ids[0] == item.ids[1])
    gate("adc", None if item.raw is None else type(item.raw) is int and 0 <= item.raw < 8)
    a,b,lo,hi=item.period
    if not (0 <= a < 16 and 0 <= b < 16 and 0 <= lo <= hi <= 64):
        raise ValueError("invalid fixture period")
    d0=lo+((b-a-lo)%16)
    candidates=tuple(range(d0,hi+1,16))
    gate("period", False if not candidates else True if len(candidates)==1 and candidates[0]>0 else None)
    left,right=item.sync
    if left > right:
        raise ValueError("invalid fixture window")
    gap=(left-5,right-5)
    if -1 <= gap[0] <= gap[1] <= 1:
        gate("sync",True)
    else:
        gate("sync",False if gap[1]<-1 or gap[0]>1 else None)
    gate("cover",item.coverage)
    if bad or unknown:
        return ("reject" if bad else "unknown", tuple(bad+unknown), None)
    return "accept",(),(Fraction(2*item.raw+1,2),candidates[0],gap)


def tally(items):
    counts=dict(accept=0,reject=0,unknown=0)
    for item in items:
        counts[assess(item)[0]]+=1
    return sum(counts.values()),counts["accept"],counts["reject"],counts["unknown"]
