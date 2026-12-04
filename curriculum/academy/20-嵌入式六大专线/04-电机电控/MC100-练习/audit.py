"""Review artificial documentation. No device, transport, settings, or real permission."""
from itertools import product

REQUIRED = ("sense", "timeline", "transform", "loop",
            "protection", "identification", "handoff")
GAPS = ("physical", "environment", "operation")

def review(rows, gaps, frozen):
    if len(rows) != len(REQUIRED) or set(dict(rows)) != set(REQUIRED):
        return "BLOCKED", "inventory"
    if set(GAPS) - set(gaps):
        return "BLOCKED", "gap"
    if not frozen:
        return "HOLD", "identity"
    values = dict(rows)
    for label in ("diff", "missing"):
        failed = tuple(k for k in REQUIRED if values[k] == label)
        if failed:
            return ("BLOCKED" if label == "diff" else "HOLD"), failed
    return "OFFLINE_ONLY", "no_operation"

def check(a,b):
    if a!=b:
        raise AssertionError((a,b))

base = tuple((k,"ok") for k in REQUIRED)
samples=(
    (base,GAPS,True,("OFFLINE_ONLY","no_operation")),
    (base[:-1],GAPS,True,("BLOCKED","inventory")),
    (base+base[:1],GAPS,True,("BLOCKED","inventory")),
    (base,GAPS[:-1],True,("BLOCKED","gap")),
    (base,GAPS,False,("HOLD","identity")),
    (base[:2]+(("transform","missing"),)+base[3:],GAPS,True,("HOLD",("transform",))),
    (base[:2]+(("transform","missing"),("loop","diff"))+base[4:],
     GAPS,True,("BLOCKED",("loop",))),
)
for i,(rows,gaps,frozen,want) in enumerate(samples,1):
    check(review(rows,gaps,frozen),want)
    print(i,*want)

count=0
levels={"ok":0,"missing":1,"diff":2}
for values in product(levels,repeat=len(REQUIRED)):
    worst=max(map(levels.get,values))
    causes=tuple(k for k,v in zip(REQUIRED,values) if levels[v]==worst)
    for gap, identity in product((False,True),repeat=2):
        want=(("BLOCKED","gap") if not gap else ("HOLD","identity") if not identity else
              (("OFFLINE_ONLY","no_operation"),("HOLD",causes),("BLOCKED",causes))[worst])
        check(review(tuple(zip(REQUIRED,values))[::-1], GAPS if gap else GAPS[:-1],
                     identity),want)
        count+=1
print(f"PASS {len(samples)} fixed, {count} independent")
