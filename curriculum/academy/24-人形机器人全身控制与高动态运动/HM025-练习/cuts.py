from fractions import Fraction as F
from itertools import product

TIMES = (F(-2), F(-1), F(0), F(1), F(2))
EVENTS = (("a",F(-1),F(3,2)),("b",F(0),F(2)),("c",F(0),F(-1)),("d",F(1),F(-3,2)))
BASE = F(5)


def need(ok, label):
    if not ok:
        raise ValueError(label)


def snapshot(t, events):
    return BASE + sum(q for _, tick, q in events if tick <= t)


def window(lo, hi, events):
    need(lo <= hi, "ordered cuts")
    ids = [name for name,_,_ in events]
    need(len(ids) == len(set(ids)), "duplicate event identifiers")
    return sum((q for _, tick, q in events if lo < tick <= hi), F(0))


def main():
    need([snapshot(t, EVENTS) for t in TIMES] == [5,F(13,2),F(15,2),6,6], "exact trajectory-free oracles")
    checks = 0
    for lo,mid,hi in product(TIMES,repeat=3):
        if lo <= mid <= hi:
            full = window(lo,hi,EVENTS)
            need(snapshot(hi,EVENTS)-snapshot(lo,EVENTS) == full, "prefix difference")
            need(window(lo,mid,EVENTS)+window(mid,hi,EVENTS) == full, "partition law")
            need(window(lo,hi,EVENTS[::-1]) == full, "order invariance")
            checks += 1
    need(window(F(-1),F(1),EVENTS) == F(-1,2), "signed event total")
    need(window(F(0),F(0),EVENTS) == 0, "empty half-open cut")
    need(sum(q for _,t,q in EVENTS if -1 <= t <= 0) != window(F(-1),F(0),EVENTS), "closed-cut negative")
    for lo,hi,rows in ((F(0),F(-1),EVENTS),(F(-1),F(1),EVENTS+EVENTS[:1])):
        try:
            window(lo,hi,rows)
        except ValueError:
            continue
        raise RuntimeError("malformed input accepted")
    print("cut partition checks:", checks)
    print("paper boundary snapshots:", *(snapshot(t, EVENTS) for t in TIMES))
    print("same-slot events, empty cut, reversal and duplicate controls: OK")


if __name__ == "__main__":
    main()
