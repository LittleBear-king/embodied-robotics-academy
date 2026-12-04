import json
from fractions import Fraction
from pathlib import Path

def distribute(capacity, jobs):
    if type(capacity) is not int or capacity < 0:
        raise ValueError("bad budget")
    pending = {}
    result = {}
    for name, weight, quota, demand in jobs:
        if name in pending or name in result or weight <= 0 or quota < 0 or demand < 0:
            raise ValueError("bad job")
        pending[name] = weight,min(quota,demand)
    left = Fraction(capacity)
    while pending:
        weights = sum(w for w,_ in pending.values())
        bounds = {name:left*w/weights for name,(w,_) in pending.items()}
        capped = [name for name,(_,cap) in pending.items() if cap <= bounds[name]]
        if not capped:
            result.update(bounds)
            left = Fraction(0)
            break
        for name in capped:
            _,cap = pending.pop(name)
            result[name] = Fraction(cap)
            left -= cap
    if sum(result.values())+left != capacity:
        raise AssertionError("model budget not conserved")
    return tuple((name,str(result[name])) for name in sorted(result)),str(left)

def count_delta(a,b):
    if a[:4] != b[:4]:
        return "incompatible",None
    if a[4] >= b[4]:
        return "bad-stage",None
    if a[5] > b[5]:
        return "regressed",None
    return "delta",b[5]-a[5]

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    data=fixture()
    for name,case in data["budgets"].items():
        print(name,*distribute(*case))
    for name,case in data["counters"].items():
        print(name,*count_delta(*case))
