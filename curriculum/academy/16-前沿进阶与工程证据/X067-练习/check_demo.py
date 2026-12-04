import json
from pathlib import Path
import sys

# Independent graph paper: height sum across four unit slots; cover [0,2.5].
# Slow-first reaches 4 at t=2, then writes five of six marks in the next unit.
def row(c, f, w, end):
    return dict(capacity_total=c, avg_capacity=f, work_by_deadline=w, finish=end)
def card(rows, verdict, state="comparable"):
    return dict(status=state, observations=rows, budget=verdict)

expected = {"goal":9,"deadline":"5/2","window":4,"cases":{
    "stable": card([row(16,"4","10","9/4")],["pass"]),
    "slow_first": card([row(16,"4","7","17/6")],["miss"]),
    "fast_first": card([row(16,"4","13","3/2")],["pass"]),
    "same_capacity_less_work": card([row(16,"4","3",None)],["miss"]),
    "bounded_gap": card([row(14,"7/2","8","11/4"), row(18,"9/2","12","11/6")],
                        ["miss","pass"],"alternatives"),
    "exact_deadline": card([row(16,"4","9","5/2")],["pass"]),
    "wrong_reference": card(None,None,"uncomparable"),
}}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent graph paper differs")
print("independent graph paper agrees")
