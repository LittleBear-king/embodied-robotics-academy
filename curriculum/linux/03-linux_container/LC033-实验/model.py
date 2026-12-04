import json
from pathlib import Path

LOWER={"card":("alpha","m0"),"guide":("notes","n0")}

def replay(events, metadata_only):
    upper={}
    tally={"copy_meta":0,"copy_data":0,"write":0,"read":0}
    snapshots=[]
    for op,name,payload in events:
        if name not in LOWER:
            raise ValueError("UNKNOWN")
        low_data,low_meta=LOWER[name]
        if op=="read":
            tally["read"]+=1
        elif op in ("meta","update","intent"):
            if name not in upper:
                upper[name]=[None,low_meta]
                tally["copy_meta"]+=1
            if upper[name][0] is None and (op!="meta" or not metadata_only):
                upper[name][0]=low_data
                tally["copy_data"]+=1
            if op=="meta":
                upper[name][1]=payload
            elif op=="update":
                upper[name][0]=payload
                tally["write"]+=1
        else:
            raise ValueError("OP")
        held=upper.get(name)
        data=low_data if held is None or held[0] is None else held[0]
        meta=low_meta if held is None else held[1]
        snapshots.append([op,name,data,meta,
                          "L" if held is None or held[0] is None else "U",
                          "L" if held is None else "U",
                          sorted(upper)])
    return snapshots,tally

def cases():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for name,mode,events,want in data:
        try:
            got=list(replay(events,mode))
        except ValueError as e:
            got=str(e)
        yield name,got,want

if __name__=="__main__":
    result=list(cases())
    for name,got,want in result:
        print(name,json.dumps(got),"PASS" if got==want else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in result))
