"""Offline paper receipts; no serial, USB or network operations."""
import json
from pathlib import Path

FIXTURE=Path(__file__).with_name("cases.json")
LAYERS=("app","usb","wire")

def analyze(layers,complete,era,length):
    expected=set(range(length))
    cover={x:set() for x in LAYERS}
    values={x:{} for x in LAYERS}
    conflict=False
    failed=set()
    for layer in LAYERS:
        for a,b,visible,status,origin in layers[layer]:
            if origin!=era or not 0<=a<b<=length or len(visible)>b-a:
                return {"status":"reject"}
            if status=="submit" and layer=="usb":
                continue
            if status!="ok":
                failed.add(layer)
                continue
            cover[layer].update(range(a,b))
            for i,value in enumerate(visible,start=a):
                if i in values[layer] and values[layer][i]!=value:
                    conflict=True
                values[layer][i]=value
    length_states = {}
    for x in LAYERS:
        length_states[x]=( "fail" if x in failed else "pass" if cover[x]==expected else
                          "fail" if complete[x] else "unknown")
    for pos in expected:
        found={vals[pos] for vals in values.values() if pos in vals}
        conflict |= len(found)>1
    joint=set.intersection(*(set(values[x]) for x in LAYERS))
    content="fail" if conflict else "pass" if joint==expected else "unknown"
    return dict(status="analyzed",length=length_states,content=content,
                common=sorted(joint),business="unknown")

def report():
    f=json.loads(FIXTURE.read_text())
    result={}
    for name,p in f["variants"].items():
        rows={}
        complete={x:True for x in LAYERS}
        for x in LAYERS:
            chosen=p.get("rows",f["layers"][x]) if x==p.get("layer") else f["layers"][x]
            era=p.get("era","A") if x==p.get("layer") else "A"
            rows[x]=[(*r[:3],r[3] if len(r)>3 else "ok",era) for r in chosen]
        if "complete" in p:
            complete[p["layer"]]=p["complete"]
        result[name]=analyze(rows,complete,"A",6)
    return result

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True))
