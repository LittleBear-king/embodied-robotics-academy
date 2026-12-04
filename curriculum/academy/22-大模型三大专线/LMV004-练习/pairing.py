"""Synthetic timestamps and hypothetical annotation boundaries only."""
import csv
from pathlib import Path
HERE=Path(__file__).resolve().parent
def classify(action, observed, clock_action, clock_observed, target=(5,12)):
    for a,b in (action,observed,target):
        if type(a) is not int or type(b) is not int or a>b: raise ValueError("bad closed bounds")
    if not clock_action or not clock_observed: raise ValueError("missing clock identity")
    if clock_action!=clock_observed: return (None,None,"incomparable_clock")
    lo,hi=observed[0]-action[1], observed[1]-action[0]
    t0,t1=target
    if lo>=t0 and hi<=t1: status="certain"
    elif hi<t0 or lo>t1: status="outside"
    else: status="possible"
    return lo,hi,status
def rows():
    with (HERE/"fixture.csv").open(encoding="utf-8",newline="") as f:
        yield from csv.DictReader(f)
def solve():
    for r in rows():
        ints=tuple(int(r[k]) for k in ("a0","a1","o0","o1"))
        yield (r["case"], *classify(ints[:2],ints[2:],r["a_clock"],r["o_clock"]))
if __name__=="__main__":
    w=csv.writer(__import__("sys").stdout,lineterminator="\n")
    w.writerow(("case","lag_low_ms","lag_high_ms","status"))
    w.writerows(solve())
