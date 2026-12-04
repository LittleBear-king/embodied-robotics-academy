import json
from pathlib import Path

IDENT = ("boot", "scope", "resource", "line", "epoch", "clock")

def delta(a, b):
    if any(not a.get(k) or a.get(k) != b.get(k) for k in IDENT):
        return ["IDENTITY", None, None]
    if a["scope"] == "system" and a["resource"] == "cpu" and a["line"] == "full":
        return ["UNSUPPORTED", None, None]
    t,u = a.get("t"), b.get("t")
    if type(t) is not int or type(u) is not int or u <= t:
        return ["CLOCK", None, None]
    x,y = a.get("total"), b.get("total")
    if type(x) is not int or type(y) is not int or min(x,y) < 0:
        return ["FIELD", None, None]
    if not 0 <= y-x <= u-t:  # exact common clock is a synthetic assumption
        return ["RANGE", None, None]
    return ["OK", y-x, u-t]

def compare_bounds(a,b,width,threshold):
    status,d,t = delta(a,b)
    if status != "OK":
        return [status,None,None]
    if type(width) is not int or type(threshold) is not int or not 0 < threshold <= width <= t:
        return ["WINDOW",None,None]
    lower, upper = max(0,d-(t-width)), min(d,width)
    return ["ALWAYS" if lower >= threshold else
            "NEVER" if upper < threshold else "UNKNOWN", lower, upper]

def rows():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    p=data["points"]
    for label,l,r,window,want in data["cases"]:
        a={**data["identity"],**p[l]}
        b={**data["identity"],**p[r]}
        yield label, compare_bounds(a,b,*window) if window else delta(a,b),want

if __name__ == "__main__":
    checks=list(rows())
    for label,got,want in checks:
        print(label,*got,"PASS" if got==want else "FAIL")
    raise SystemExit(any(got!=want for _,got,want in checks))
