import json
from pathlib import Path

SCOPE=("image","ticket","role","clock")
SOURCE={"service":"app-check","peripheral":"device-witness"}

def judge(c,t,records):
    result=dict(state="outside-trial",ignored=0,witnesses={},confirm_written=False,actual_run=False)
    if type(t) is not int or not c["begin"]<=t<c["end"]:
        return result|dict(ignored=len(records))
    accepted={k:[] for k in SOURCE}
    ignored=0
    for r in records:
        name=r.get("kind")
        m,s=r.get("made"),r.get("seen")
        if (name not in SOURCE or SOURCE[name]!=r.get("source")
            or any(r.get(k)!=c[k] for k in SCOPE)
            or any(type(x) is not int for x in (m,s))
            or not c["begin"]<=m<=s<=t or t-m>c["ttl"]
            or type(r.get("okay")) is not bool):
            ignored+=1
            continue
        accepted[name].append((m,r["okay"]))
    states={k:{v for m,v in rows} for k,rows in accepted.items()}
    if any(len(v)>1 for v in states.values()):
        outcome="conflicting"
    elif any(v=={False} for v in states.values()):
        outcome="readiness-failed"
    elif not all(states.values()):
        outcome="pending"
    else:
        a,b=accepted["service"],accepted["peripheral"]
        outcome=("eligible-to-recommend" if any(abs(m-n)<=c["gap"] for m,_ in a for n,_ in b)
                 else "not-coherent")
    return result|dict(state=outcome,ignored=ignored,
                       witnesses={k:len(v) for k,v in accepted.items()})

def card(c,k,m,s,v):
    return dict(**{i:c[i] for i in SCOPE},kind=k,source=SOURCE[k],made=m,seen=s,okay=v)

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    c=f["context"]
    print(json.dumps({k:judge(c,15,[card(c,*row) for row in v])
                      for k,v in f["examples"].items()},sort_keys=True))
