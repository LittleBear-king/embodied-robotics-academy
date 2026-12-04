import json
from pathlib import Path

KINDS=("io","mmio","halt","interrupt","error")


def report(case):
    start,end=case["window"]
    if type(start) is not int or type(end) is not int or start>=end:
        raise ValueError("bad window")
    table={}
    for gen,cpu,seq,kind,t in case["rows"]:
        if gen!=case["generation"] or cpu!=case["vcpu"]:
            continue
        if kind not in ("enter",*KINDS) or type(t) is not int or t<0:
            raise ValueError("bad evidence")
        token=(seq,kind=="enter")
        if token in table:
            return dict(status="ambiguous")
        table[token]=(kind,t)
    paired={}
    missing=[]
    for seq in sorted(seq for seq,entry in table if entry):
        t=table[(seq,True)][1]
        if not start<=t<end:
            continue
        out=table.get((seq,False))
        if out is None or out[1]>=end:
            missing.append(seq)
            continue
        kind,finish=out
        if finish<t:
            return dict(status="invalid-time")
        paired[seq]=[kind,finish-t]
    reasons={k:0 for k in KINDS}
    for k,_ in paired.values():
        reasons[k]+=1
    return dict(status="covered" if not missing else "partial",
                entered=len(paired)+len(missing), missing=missing, reasons=reasons,
                named_exits=sum(reasons[k] for k in KINDS[:3]),
                paired_ticks=sum(t for _,t in paired.values()))


def load():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))


def examples():
    raw=load()
    for f in raw["cases"]:
        case={**raw["base"],**{k:v for k,v in f.items() if k in ("rows","window")}}
        if "omit" in f:
            case["rows"]=[r for i,r in enumerate(case["rows"]) if i not in f["omit"]]
        if "extra" in f:
            case["rows"]=[*case["rows"],*f["extra"]]
        yield f,case


if __name__=="__main__":
    for f,c in examples():
        print(f["name"],json.dumps(report(c)))
