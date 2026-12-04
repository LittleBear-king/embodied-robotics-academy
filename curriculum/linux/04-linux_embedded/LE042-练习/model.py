"""Offline arithmetic for a synthetic I2C budget. No device or OS interfaces."""
from fractions import Fraction
import json
from pathlib import Path


def positive_int(x):
    return type(x) is int and x > 0


def nonnegative_int(x):
    return type(x) is int and x >= 0


def service(row, hz):
    if (set(row) != {"index","data","period","extra"} or not positive_int(hz)
            or any(not positive_int(row[k]) for k in ("index","data","period"))
            or not isinstance(row["extra"],list) or len(row["extra"]) != 2):
        raise ValueError("invalid synthetic flow")
    low, high = row["extra"]
    if not nonnegative_int(low) or (high is not None and
                                    (not nonnegative_int(high) or high < low)):
        raise ValueError("invalid extra wait")
    slots = 9 * (2 + row["index"] + row["data"])
    minimum = Fraction(slots*1000000, hz)
    return slots, minimum, [minimum + low, None if high is None else minimum + high]


def weighted(items):
    low = high = Fraction(0)
    for (a,b), weight in items:
        if weight < 0:
            raise ValueError("negative work weight")
        if weight == 0:
            continue
        low += a * weight
        high = None if b is None or high is None else high + b * weight
    return [low,high]


def within(bounds, ceiling):
    lo,hi = bounds
    if lo > ceiling:
        return "fail"
    if hi is None or hi > ceiling:
        return "unknown"
    return "pass"


def printable(bounds):
    return [None if x is None else str(x) for x in bounds]


def assess(row):
    if set(row) != {"aligned","hz","limit","flows","window"}:
        raise ValueError("invalid scenario fields")
    if row["aligned"] is not None and type(row["aligned"]) is not bool:
        raise ValueError("invalid scope")
    if row["aligned"] is not True:
        return dict(decision="hold", scope="not-confirmed", average=None, window=None)
    num,denom = row["limit"]
    if not nonnegative_int(num) or not positive_int(denom) or not row["flows"]:
        raise ValueError("invalid service contract")
    ceiling = Fraction(num,denom)
    facts = {k:service(v,row["hz"]) for k,v in row["flows"].items()}
    ratios = weighted((facts[k][2],Fraction(1,v["period"])) for k,v in row["flows"].items())
    ave = within(ratios,ceiling)
    window = row["window"]
    short, job = "unknown", None
    if window is not None:
        counts, duration = window["counts"],window["usec"]
        if (set(window) != {"counts","usec"} or set(counts) != set(facts)
                or not positive_int(duration) or any(not nonnegative_int(v) for v in counts.values())):
            raise ValueError("invalid stated due work")
        work = weighted((v[2],counts[name]) for name,v in facts.items())
        short = within(work,duration)
        job = dict(work=printable(work),window_us=duration,status=short)
    decision = "reject" if "fail" in (ave,short) else "hold" if "unknown" in (ave,short) else "pass-demand"
    return dict(decision=decision,scope="confirmed",average=dict(demand=printable(ratios),status=ave),
                window=job,flows={k:dict(slots=v[0],ideal_us=str(v[1]),cost=printable(v[2]))
                                  for k,v in facts.items()})


if __name__ == "__main__":
    packet = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for case in packet["cases"]:
        row = {**packet["base"],**case.get("change",{})}
        row["flows"] = {k:{**flow,**case.get("flow_change",{}).get(k,{})}
                        for k,flow in row["flows"].items()}
        print(json.dumps(dict(name=case["name"],**assess(row)),sort_keys=True))
