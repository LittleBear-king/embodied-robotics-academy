"""Symbolic single-request histories only. No drivers, device calls or timers."""
from itertools import product
import sys

TERMINAL = {"ok","cancelled","expired"}
TABLE = {
    ("idle","start"): "submitted",
    ("submitted","accept"): "pending",
    ("submitted","cancel"): "cancelled",
    ("submitted","expire"): "expired",
    ("pending","complete"): "ok",
    ("pending","cancel"): "cancelled",
    ("pending","expire"): "expired",
}


def step(history):
    phase, ident = "idle", None
    counts = dict(terminal=0, foreign=0, unexpected=0, after=0)
    states = []
    for kind, key in history:
        if phase == "idle":
            if kind == "start":
                phase, ident = "submitted", key
            else:
                counts["unexpected"] += 1
        elif key != ident:
            counts["foreign"] += 1
        elif phase in TERMINAL:
            counts["after"] += 1
        elif (phase,kind) not in TABLE:
            counts["unexpected"] += 1
        else:
            phase = TABLE[(phase,kind)]
            if phase in TERMINAL:
                counts["terminal"] += 1
        states.append(phase)
    return states, counts


def oracle(prefix):
    lifecycle = next((i for i,(e,_) in enumerate(prefix) if e=="start"),None)
    if lifecycle is None:
        return "idle"
    key = prefix[lifecycle][1]
    same = [(i,e) for i,(e,k) in enumerate(prefix) if i>lifecycle and k==key]
    first_accept = next((i for i,e in same if e=="accept"),len(prefix))
    for i,e in same:
        if e in ("cancel","expire"):
            return {"cancel":"cancelled","expire":"expired"}[e]
        if i > first_accept and e=="complete":
            return "ok"
    return "pending" if first_accept<len(prefix) else "submitted"


def check(got,want):
    if got != want:
        raise AssertionError((got,want))


def main():
    good = [("start",1),("accept",1),("complete",1),("complete",1)]
    late = [("start",1),("accept",1),("expire",1),("complete",1)]
    early = [("start",1),("complete",1),("accept",2),("accept",1),("cancel",1)]
    for h,w in [(good,["submitted","pending","ok","ok"]),
                (late,["submitted","pending","expired","expired"]),
                (early,["submitted","submitted","submitted","pending","cancelled"])]:
        states, counts = step(h)
        check(states,w)
        check(states,[oracle(h[:j+1]) for j in range(len(h))])
        check(counts["terminal"],1)
    deck=tuple(product(("start","accept","complete","expire","cancel"),(1,2)))
    n = 0
    for h in product(deck,repeat=4):
        states, counts=step(h)
        check(states,[oracle(h[:j+1]) for j in range(len(h))])
        check(counts["terminal"],int(states[-1] in TERMINAL))
        n += 1
    print(f"3 anchored histories; {n} histories / {n*4} oracle prefixes")
    if "report" in sys.argv:
        for h in good,late,early:
            print(*step(h))


if __name__=="__main__":
    main()
