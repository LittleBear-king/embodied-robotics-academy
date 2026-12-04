import argparse
from collections import Counter
from itertools import product


def check(ok, text):
    if not ok:
        raise RuntimeError(text)


def reason(present, conflict, same_scope, stale, aligned):
    if not present:
        return "absent"
    if conflict:
        return "conflict"
    if not same_scope:
        return "scope"
    if stale:
        return "stale"
    if not aligned:
        return "clock"
    return None


def deadline(start, end, limit):
    lo, hi = end[0]-start[1], end[1]-start[0]
    if hi <= limit:
        return "timely"
    return "late" if lo > limit else "ambiguous"


def classify(start, end, flags):
    blocker = reason(*flags)
    if blocker is not None:
        return "unknown", blocker
    stat = deadline(start, end, 5)
    return ("unknown","ambiguous") if stat == "ambiguous" else (stat,"proved")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    clear = (True,False,True,False,True)
    fixtures = [
        ((1,2),(4,5),clear,("timely","proved")),
        ((2,3),(7,7),clear,("timely","proved")),
        ((1,2),(8,9),clear,("late","proved")),
        ((0,1),(5,7),clear,("unknown","ambiguous")),
        ((1,2),(4,5),(True,False,True,False,False),("unknown","clock")),
        ((1,2),(4,5),(True,False,False,False,True),("unknown","scope")),
        ((1,2),None,(False,False,True,False,True),("unknown","absent")),
        ((1,2),(4,5),(True,False,True,True,True),("unknown","stale")),
        ((1,2),(4,5),(True,True,True,False,True),("unknown","conflict")),
    ]
    counter = Counter()
    for start, end, flags, expected in fixtures:
        result = classify(start,end,flags)
        check(result == expected, "fixture mismatch")
        counter[result[0]] += 1
    check(counter == Counter(timely=2, late=1, unknown=6), "fixture totals")
    check(7-2==5 and deadline((2,3),(7,7),5)=="timely", "inclusive boundary")
    check(18-20==-2 and deadline((1,2),(8,9),5)=="late", "observed-time counterexample")
    opts = [(a,b) for a in range(4) for b in range(a,4)]
    n = 0
    for a,b,lim in product(opts,opts,range(3)):
        values = {y-x<=lim for x in range(a[0],a[1]+1) for y in range(b[0],b[1]+1)}
        ref = "ambiguous" if len(values)>1 else ("timely" if True in values else "late")
        check(ref==deadline(a,b,lim), "time grid disagreement")
        n += 1
    m = 0
    order = ["absent","conflict","scope","stale","clock"]
    for present, conflict, scope, stale, aligned in product((False,True),repeat=5):
        defects = set()
        for name, flag in zip(order, (not present,conflict,not scope,stale,not aligned)):
            if flag:
                defects.add(name)
        ref = next((name for name in order if name in defects),None)
        check(reason(present,conflict,scope,stale,aligned) == ref, "precedence grid disagreement")
        m += 1
    check((n,m)==(300,32), "coverage mismatch")
    print(f"contract=LO091-v1 fixtures=9 timely=2 late=1 unknown=6 equality=1 "
          f"unknown_causes=ambiguous/clock/scope/absent/stale/conflict "
          f"naive_observed_span=-2 interval_grid={n} gate_grid={m}")


if __name__ == "__main__":
    main()

