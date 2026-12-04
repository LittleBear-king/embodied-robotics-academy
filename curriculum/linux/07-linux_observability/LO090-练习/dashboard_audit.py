import argparse
from collections import Counter
from fractions import Fraction
from itertools import product


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def classify(start, end, limit):
    lower = end[0]-start[1]
    upper = end[1]-start[0]
    if upper <= limit:
        return "timely"
    return "late" if lower > limit else "unknown"


def decision(timely, late):
    n = timely+late
    if n < 5:
        return "insufficient"
    return "trigger" if Fraction(late,n) >= Fraction(1,4) else "no_trigger"


BASE = [
    (1,"a",1,"endpoint",True,(6,7)), (1,"a",1,"endpoint",True,(6,7)),
    (2,"b",1,"endpoint",True,(8,9)), (3,"c",1,"endpoint",True,(5,7)),
    (4,"e",0,"endpoint",True,(3,4)), (5,"f",1,"echo",True,(3,4)),
    (6,"g",1,"endpoint",False,(2,2)), (7,"j",1,"endpoint",True,(7,7)),
]
PLANS = {"a":(2,3),"b":(1,2),"c":(0,1),"d":(0,1),"e":(0,1),
         "f":(0,1),"g":(0,0),"h":(0,1),"i":(0,1),"j":(3,3)}


def audit(rows):
    uniques = {}
    for eid, *rest in rows:
        core = tuple(rest)
        check(eid not in uniques or uniques[eid] == core, "contradictory fixture")
        uniques[eid] = core
    qualified = {}
    comparable = 0
    for item, era, kind, aligned, end in uniques.values():
        if item in PLANS and era == 1 and kind == "endpoint":
            check(item not in qualified, "ambiguous terminal")
            comparable += int(aligned)
            qualified[item] = classify(PLANS[item],end,5) if aligned else "unknown"
    results = Counter(qualified.get(key,"unknown") for key in PLANS)
    return len(rows),len(uniques),len(qualified),comparable,results


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    base = audit(BASE)
    check(base == (8,7,5,4,Counter(timely=2,late=1,unknown=7)), "base fixture mismatch")
    modified = [*BASE[:6],(6,"g",1,"endpoint",True,(2,2)),BASE[-1]]
    fast = audit(modified+[(8,"d",1,"endpoint",True,(3,4))])[-1]
    slow = audit(modified+[(8,"d",1,"endpoint",True,(9,9))])[-1]
    check((fast["timely"],fast["late"],fast["unknown"]) == (4,1,5), "fast fixture mismatch")
    check((slow["timely"],slow["late"],slow["unknown"]) == (3,2,5), "slow fixture mismatch")
    policies = tuple(decision(f["timely"],f["late"]) for f in (base[-1],fast,slow))
    check(policies == ("insufficient","no_trigger","trigger"), "decision mismatch")
    check(18-20 == -2 and classify((1,2),(8,9),5) == "late", "clock example mismatch")
    check(Fraction(base[-1]["late"]+base[-1]["unknown"], len(PLANS)) == Fraction(4,5), "misclassification example")
    check(audit(BASE[::-1]) == base and audit(BASE[:1]+BASE[2:])[1:] == base[1:], "replica or order leak")
    filtered, lost = {"h"}, {"i"}
    check(len(filtered)==len(lost)==1 and not filtered&lost, "loss accounting")
    opts = [(a,b) for a in range(4) for b in range(a,4)]
    interval_grid = 0
    for a,b,lim in product(opts,opts,range(3)):
        results = {y-x <= lim for x in range(a[0],a[1]+1) for y in range(b[0],b[1]+1)}
        ref = "unknown" if len(results)>1 else ("timely" if True in results else "late")
        check(classify(a,b,lim) == ref, "reference time check")
        interval_grid += 1
    policy_grid = 0
    for timely,late in product(range(9),repeat=2):
        n = timely+late
        ref = "insufficient" if n<5 else ("trigger" if 4*late>=n else "no_trigger")
        check(decision(timely,late)==ref, "reference policy check")
        policy_grid += 1
    check(interval_grid ==300 and policy_grid==81, "wrong test sizes")
    print(f"contract=LO090-v1 planned=10 observed=8 unique=7 linked=5 comparable=4 decided=3 "
          f"timely=2 late=1 unknown=7 filtered=1 observer_loss=1 "
          f"decisions={'/'.join(policies)} raw_false_late=8/10 inverse_observed=-2 "
          f"interval_grid={interval_grid} policy_grid={policy_grid}")


if __name__ == "__main__":
    main()

