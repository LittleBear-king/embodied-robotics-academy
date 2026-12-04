import json
from pathlib import Path

def merge(xs,c):
    spans=[]
    for a,b in xs:
        if type(a) is not int or type(b) is not int or not c["start"]<=a<b<=c["end"]:
            raise ValueError("span")
        spans.append((a,b))
    acc=[]
    for a,b in sorted(spans):
        if acc and a<=acc[-1][1]:
            acc[-1]=(acc[-1][0],max(b,acc[-1][1]))
        else:
            acc.append((a,b))
    return acc

def cross(xs,ys):
    i=j=0
    total=0
    while i<len(xs) and j<len(ys):
        a,b=xs[i]
        c,d=ys[j]
        total+=max(0,min(b,d)-max(a,c))
        if b<d:
            i+=1
        else:
            j+=1
    return total

def measure(c,waits,pressure,rs):
    if type(c["start"]) is not int or type(c["end"]) is not int or c["start"]>=c["end"]:
        raise ValueError("window")
    w,p=merge(waits,c),merge(pressure,c)
    accepted=[]
    rejected=0
    for r in rs:
        if r["kind"]!="direct-wait" or any(r.get(k)!=c[k] for k in ("request","thread","scope","clock")):
            rejected+=1
        else:
            accepted.append(r["at"])
    d=merge(accepted,c)
    return {"wait":sum(b-a for a,b in w),"pressure":sum(b-a for a,b in p),
            "overlap":cross(w,p),"direct":cross(w,d),"rejected":rejected}

def fixture():
    return json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf-8"))

if __name__=="__main__":
    f=fixture()
    print(json.dumps(measure(f["context"],f["wait"],f["pressure"],f["receipts"]),sort_keys=True))
