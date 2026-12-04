from fractions import Fraction
import json
from pathlib import Path


def schedule(weights, eligible):
    work = dict.fromkeys(weights,0)
    trace = []
    for group in eligible:
        candidates = [key for key in group if key in weights]
        who = min(candidates,key=lambda k:(Fraction(work[k],weights[k]),k),default=None)
        trace.append(who)
        if who is not None:
            work[who] += 1
    return trace, work, {k:str(Fraction(work[k],w)) for k,w in weights.items()}


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    d = load()
    groups = [[k for k,(lo,hi) in d["ready"].items() if lo <= i < hi] for i in range(d["horizon"])]
    for mode, w in d["modes"].items():
        trace, service, v = schedule(w,groups)
        print(f"{mode}: timeline={''.join(trace)} service={service} normalized={v}")
