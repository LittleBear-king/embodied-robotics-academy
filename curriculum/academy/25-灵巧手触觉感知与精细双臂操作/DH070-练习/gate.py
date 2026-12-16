"""Offline synthetic review certificate; not an actuator or release gate."""
from dataclasses import dataclass, replace
from itertools import product

CELLS = (
    ("before", "scope"),
    ("shared", "window"),
    ("shared", "identity"),
    ("shared", "support"),
    ("shared", "candidate"),
    ("after", "scope"),
)
PASS, FAIL, UNKNOWN = "P", "F", "U"

@dataclass(frozen=True)
class Receipt:
    revision: str
    cell: tuple[str, str]
    status: str
    witness: str

def normalize(rows, rev):
    relevant = {e for e in rows if e.revision == rev}
    extra = tuple(sorted({e.cell for e in relevant if e.cell not in CELLS}))
    blockers, failures, passed = [], [], []
    for c in CELLS:
        r = [e for e in relevant if e.cell == c]
        if not r:
            blockers.append((c,"missing"))
        elif len(r) != 1:
            blockers.append((c,"conflict"))
        elif r[0].status not in (PASS,FAIL,UNKNOWN) or not r[0].witness.strip():
            blockers.append((c,"invalid"))
        elif r[0].status == UNKNOWN:
            blockers.append((c,"unresolved"))
        elif r[0].status == FAIL:
            failures.append((c,r[0].witness))
        else:
            passed.append((c,r[0].witness))
    return tuple(blockers),tuple(failures),tuple(passed),extra

def report(rows, rev):
    blockers, failures, passed, extra = normalize(rows,rev)
    if failures:
        verdict = "counterexample"
    elif blockers or extra:
        verdict = "unresolved"
    else:
        verdict = "accepted-paper-only"
    return verdict, blockers, failures, passed, extra

def brute_truth(statuses):
    values = tuple((True,) if x==PASS else (False,) if x==FAIL else (False,True)
                   for x in statuses)
    truths = {all(choice) for choice in product(*values)}
    return ("accepted-paper-only" if truths=={True}
            else "counterexample" if truths=={False}
            else "unresolved")

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    rev="paper-R2"
    profiles = 0
    for values in product((PASS,FAIL,UNKNOWN),repeat=len(CELLS)):
        rows = tuple(Receipt(rev,c,v,f"fixture-{i}-{v}")
                     for i,(c,v) in enumerate(zip(CELLS,values)))
        got = report(rows,rev)
        check(got[0]==brute_truth(values),values)
        check(got==report(rows[::-1],rev),("order",values))
        profiles+=1
    good=tuple(Receipt(rev,c,PASS,f"w-{i}") for i,c in enumerate(CELLS))
    check(report(good[:-1],rev)[0]=="unresolved","missing")
    check(report(good[:-1]+(replace(good[-1],revision="paper-R1"),),rev)[0]=="unresolved","stale")
    with_extra=good+(Receipt(rev,("shared","other"),PASS,"unexpected"),)
    check(report(with_extra,rev)[0]=="unresolved" and report(with_extra,rev)[4],"extra")
    check(report(good+(good[1],),rev)==report(good,rev),"duplicate")
    conflict=good+(replace(good[1],status=FAIL,witness="incompatible"),)
    check(report(conflict,rev)[0]=="unresolved" and report(conflict,rev)[1][0][1]=="conflict","conflict")
    blank=good[:-1]+(replace(good[-1],witness=" "),)
    check(report(blank,rev)[1][0][1]=="invalid","blank")
    fail=good[:2]+(replace(good[2],status=FAIL,witness="paper-counterexample"),)+good[3:-1]
    answer=report(fail,rev)
    check(answer[0]=="counterexample" and len(answer[1])==len(answer[2])==1,"fail-retains-gap")
    print(f"{profiles} finite truth profiles; 7 receipt controls; synthetic paper only")

if __name__=="__main__":
    main()
