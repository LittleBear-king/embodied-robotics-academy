from itertools import product

KEY = ("paper_cursor", 7, 3)
OLD = ("paper_cursor", 6, 3)
FRESH = (9, 11)
OPEN, RX_END, APPLY_END, ARRIVE_END = 0, 3, 6, 10


def review(layers, samples, cut, covered=True):
    def layer(kind, end):
        marks = {at for key, role, at, seen in layers
                 if (key, role) == (KEY, kind) and OPEN <= at <= seen <= min(cut,end)}
        return next(iter(marks)) if len(marks) == 1 else None

    def missing(end):
        return "WAIT" if cut < end else "UNCONFIRMED" if covered else "UNKNOWN"

    receive = layer("inlet", RX_END)
    effect = layer("active", APPLY_END)
    timing = (effect is not None and receive is not None and receive <= effect)
    observed = {}
    for key, role, at, seen, value in samples:
        if (key, role) == (KEY, "measurement") and OPEN <= at <= seen <= min(cut, ARRIVE_END):
            observed.setdefault(at, set()).add(value)
    qualified = {t for t, v in observed.items()
                 if len(v) == 1 and FRESH[0] <= next(iter(v)) <= FRESH[1]}
    route = (receive is not None, timing)
    arrived = timing and any({t,t+1,t+2} <= qualified
                             for t in range(effect, ARRIVE_END-1))
    return ("YES" if route[0] else missing(RX_END),
            "YES" if route[1] else missing(APPLY_END),
            "YES" if arrived else missing(ARRIVE_END))


def main():
    a = (KEY,"inlet",2,2)
    b = (KEY,"active",5,5)
    base = [a,b]
    def m(t,v=10,k=KEY,kind="measurement",seen=None):
        return k,kind,t,t if seen is None else seen,v

    points = [m(8,9),m(9,10),m(10,11)]
    def q(l=base,s=points,cut=10,coverage=True):
        return review(l,s,cut,coverage)

    cases = [
        (q(), ("YES","YES","YES")),
        (q(s=[]), ("YES","YES","UNCONFIRMED")),
        (q(l=[a]), ("YES","UNCONFIRMED","UNCONFIRMED")),
        (q(l=[b]), ("UNCONFIRMED","UNCONFIRMED","UNCONFIRMED")),
        (q(l=[(KEY,"transport",2,2),b]), ("UNCONFIRMED","UNCONFIRMED","UNCONFIRMED")),
        (q(l=[(OLD,"inlet",2,2),b]), ("UNCONFIRMED","UNCONFIRMED","UNCONFIRMED")),
        (q(l=[a,(OLD,"active",5,5)]), ("YES","UNCONFIRMED","UNCONFIRMED")),
        (q(l=[a,(KEY,"active",1,5)]), ("YES","UNCONFIRMED","UNCONFIRMED")),
        (q(l=[(KEY,"inlet",3,3),(KEY,"active",6,6)]), ("YES","YES","YES")),
        (q(l=[(KEY,"inlet",3,4),b]), ("UNCONFIRMED","UNCONFIRMED","UNCONFIRMED")),
        (q(l=[a,(KEY,"active",6,7)]), ("YES","UNCONFIRMED","UNCONFIRMED")),
        (q(l=base+[(KEY,"active",6,6)]), ("YES","UNCONFIRMED","UNCONFIRMED")),
        (q(l=base+base), ("YES","YES","YES")),
        (q(s=[m(8),m(10),m(10)]), ("YES","YES","UNCONFIRMED")),
        (q(s=[m(8),m(9,12),m(10)]), ("YES","YES","UNCONFIRMED")),
        (q(s=points+[m(9,12)]), ("YES","YES","UNCONFIRMED")),
        (q(s=points+[m(9,12,k=OLD)]), ("YES","YES","YES")),
        (q(s=[m(t,k=OLD) for t in (8,9,10)]), ("YES","YES","UNCONFIRMED")),
        (q(s=[m(t,kind="echo") for t in (8,9,10)]), ("YES","YES","UNCONFIRMED")),
        (q(s=[m(t) for t in (2,3,4)]), ("YES","YES","UNCONFIRMED")),
        (q(s=[m(t) for t in (5,6,7)]), ("YES","YES","YES")),
        (q(s=[m(8),m(9),m(10,seen=11)],cut=11), ("YES","YES","UNCONFIRMED")),
        (q(cut=9), ("YES","YES","WAIT")),
        (q(cut=4), ("YES","WAIT","WAIT")),
        (q(s=[],coverage=False), ("YES","YES","UNKNOWN")),
        (q(coverage=False), ("YES","YES","YES")),
    ]
    for i,(got,want) in enumerate(cases,1):
        if got != want:
            raise AssertionError((i,got,want))

    grid = 0
    for start, end, cut, readings in product(range(3,8),range(7,11),range(5,12),
                                              product((None,8,9,11,12),repeat=3)):
        stamps = (end-2,end-1,end)
        rows = [m(t,v) for t,v in zip(stamps,readings) if v is not None]
        expected = ("YES" if start <= 6 and stamps[0] >= start and end <= min(cut,10)
                    and all(v in (9,11) for v in readings) else
                    "WAIT" if cut < 10 else "UNCONFIRMED")
        got = q(l=[a,(KEY,"active",start,start)],s=rows,cut=cut)[-1]
        if got != expected:
            raise AssertionError((start,end,cut,readings,got,expected))
        grid += 1
    print("SYNTHETIC ONLY: three paper confirmations; no devices, clocks, or frames")
    print(f"PASS: {len(cases)} fixed cases; {grid} independent dwell contrasts")


if __name__ == "__main__":
    main()
