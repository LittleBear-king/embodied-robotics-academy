import json
from pathlib import Path

LOWER={"card":8,"guide":4}
UNIT=4

def cost(n):
    return (n+UNIT-1)//UNIT

def run(c):
    upper={}
    receipts=[]
    cap,slots=c["budget"]
    if type(cap) is not int or type(slots) is not int or min(cap,slots)<0:
        raise ValueError("BUDGET")
    for op,key,n in c["events"]:
        if key not in LOWER or op not in ("read","write","hide","discard"):
            raise ValueError("INPUT")
        if op=="write" and (type(n) is not int or n<0) or op!="write" and n is not None:
            raise ValueError("VALUE")
        used=sum(cost(v) for v in upper.values() if v is not None)
        peak,objects=used,len(upper)
        state="READ"
        if op=="discard":
            upper.pop(key,None)
            state="DISCARD"
        if op in ("write","hide"):
            if op=="write":
                peak+=cost(n)
            objects+=1
            over=[]
            if peak>cap:
                over.append("UNITS")
            if objects>slots:
                over.append("SLOTS")
            if over:
                state="+".join(over)
            else:
                upper[key]=n
                state="STORED" if op=="write" else "HIDDEN"
        used=sum(cost(v) for v in upper.values() if v is not None)
        origin="L" if key not in upper else "HIDE" if upper[key] is None else "U"
        receipts.append([state,used,len(upper),peak,objects,origin,upper.get(key,LOWER[key])])
    return receipts

def cases():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for x in data:
        try:
            got=run(x)
        except ValueError as e:
            got=str(e)
        yield x["name"],got,x["expected"]

if __name__=="__main__":
    rows=list(cases())
    for n,a,b in rows:
        print(n,json.dumps(a),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
