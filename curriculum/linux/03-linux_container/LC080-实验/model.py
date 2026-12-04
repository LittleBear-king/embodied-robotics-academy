"""Paper comparison only. No runtime or system counters."""
import json
from fractions import Fraction
from pathlib import Path

MATCH = ("work","epoch","clock","scope","support","window","demand")

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def audit(contract, run):
    for k in MATCH:
        if type(run[k]) is not type(contract[k]) or run[k] != contract[k]:
            return "incomparable:"+k, None
    demand, window, deadline, min_good = (contract[k] for k in ("demand","window","deadline","min_good"))
    if not all(type(v) is int for v in (demand,window,deadline,min_good)) or not (
        0 < min_good <= demand and 0 <= deadline <= window
    ):
        raise ValueError("bad limits")
    jobs = run["jobs"]
    costs = tuple(run[k] for k in ("ready","cpu","memory","disk"))
    if len(jobs) != demand or any(v is not None and (type(v) is not int or not 0 <= v <= window)
                                  for v in jobs):
        raise ValueError("bad jobs")
    if any(type(v) is not int or v < 0 for v in costs) or costs[0] > window:
        raise ValueError("bad cost")
    good = sum(v is not None and v <= deadline for v in jobs)
    counts = (good, sum(v is not None and v > deadline for v in jobs), jobs.count(None))
    if good < min_good:
        return "ineligible", counts
    return "qualified", (counts, *costs, Fraction(costs[1],good))

def compare(contract,left,right):
    a,x = audit(contract,left)
    b,y = audit(contract,right)
    if (a,b)!=("qualified","qualified"):
        return "no_cost_ranking"
    signs = {(u>v)-(u<v) for u,v in zip(x[1:],y[1:])} - {0}
    return {frozenset(): "tie", frozenset({-1}):"left_dominates",
            frozenset({1}):"right_dominates", frozenset({-1,1}):"tradeoff"}[frozenset(signs)]

if __name__=="__main__":
    d=load()
    for name,r in d["runs"].items():
        print(name,*audit(d["contract"],r))
    r=d["runs"]
    for name in ("container","fast_but_incomplete","wrong_scope"):
        print("vm vs",name,compare(d["contract"],r["vm"],r[name]))
    print("real_vm_container_measurement=NOT_RUN")
