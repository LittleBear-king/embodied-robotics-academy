"""Clock arithmetic on fictional numbers, never reads real clocks."""
import json
from fractions import Fraction
from pathlib import Path

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def bracket(pair):
    h1,g2,g3,h4 = pair
    if any(type(t) is not int for t in pair) or h4 < h1 or g3 < g2:
        raise ValueError("bad local order")
    lo,hi = g3-h4,g2-h1
    if lo > hi:
        raise ValueError("inconsistent pair")
    return lo,hi

def estimate(key, expected, anchors, rate, host, guest):
    if tuple(key) != tuple(expected):
        return "foreign", None
    if type(host) is not int or type(guest) is not int or rate < 0:
        raise ValueError("bad coordinates")
    bands = []
    seen = set()
    for t,lo,hi in anchors:
        if any(type(v) is not int for v in (t,lo,hi)) or lo > hi or t in seen:
            raise ValueError("bad anchor")
        seen.add(t)
        width = rate * abs(host-t)
        bands.append((lo-width,hi+width))
    if not bands:
        return "unknown", None
    lo,hi = max(a for a,_ in bands), min(b for _,b in bands)
    if lo > hi:
        return "conflict", None
    # Event at guest time is compared to guest clock at the queried host instant.
    diff = (guest-host-hi,guest-host-lo)
    label = "after" if diff[0] > 0 else "before" if diff[1] < 0 else "unresolved"
    return label, diff

if __name__ == "__main__":
    d = load()
    lo,hi = bracket(d["pair"])
    print("pair",lo,hi,"mid",Fraction(lo+hi,2),"width",hi-lo)
    for name,(h,g) in d["queries"].items():
        label, interval = estimate(d["identity"],d["identity"],d["anchors"],
                                   Fraction(*d["rate_uncertainty"]),h,g)
        print(name, label, *(map(str,interval)))
    print("real_clock_measurement=NOT_RUN")
