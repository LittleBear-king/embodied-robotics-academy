import json
from pathlib import Path

LAYER={
 "advertised":"platform", "accessible":"host", "api":"kvm",
 "vcpu":"kvm", "run":"kvm", "exit-io":"kvm",
 "device-accepted":"monitor", "guest-marker":"guest"
}
ORDER=tuple(LAYER)
UNIT="synthetic-tick"

def inspect(case):
    accepted={}
    rejected=[]
    for kind, source, gen, vc, t in case["rows"]:
        if kind not in LAYER or LAYER[kind]!=source:
            rejected.append([kind,"layer"])
        elif gen!=case["generation"] or vc!=case["vcpu"]:
            rejected.append([kind,"scope"])
        elif kind in accepted:
            rejected.append([kind,"duplicate"])
        elif type(t) is not int or t<0:
            rejected.append([kind,"clock"])
        else:
            accepted[kind]=t
    prefix=[]
    prev=-1
    for k in ORDER:
        if k not in accepted:
            break
        t=accepted[k]
        if t<prev:
            rejected.append([k,"order"])
            break
        prefix.append(k)
        prev=t
    span=accepted["exit-io"]-accepted["run"] if "exit-io" in prefix else None
    if any(reason=="duplicate" for _,reason in rejected):
        span=None
        conclusion="ambiguous"
    else:
        conclusion=prefix[-1] if prefix else "unknown"
    return dict(stage=conclusion,span=span,unit=UNIT if span is not None else None,
                rejected=rejected)

def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

def examples():
    raw=load()
    for f in raw["cases"]:
        rows={r[0]:r[:] for r in raw["base"]}
        for key,edits in f.get("edit",{}).items():
            for col,value in edits:
                rows[key][col]=value
        for key in f.get("omit",[]):
            del rows[key]
        yield f,dict(generation=8,vcpu="paper-0",rows=list(rows.values())+f.get("extra",[]))

if __name__=="__main__":
    for f,c in examples():
        print(f["name"],json.dumps(inspect(c)))
