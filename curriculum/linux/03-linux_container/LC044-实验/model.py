import json
from pathlib import Path

def replay(events):
    phase="ABSENT"
    draft="v1"
    active=frozen=None
    owned=set()
    seen=set()
    starts=[]
    receipts=[]
    out=[]
    for op,g,value in events:
        code=0
        if op=="edit":
            if isinstance(value,str):
                draft=value
            else:
                code=42
        elif op=="create":
            if active is not None or g in seen:
                code=40
            elif draft not in {"v1","v2"}:
                code=42
            else:
                frozen=draft
                active=g
                seen.add(g)
                owned={"private-root","stage-marker"}
                phase="CREATED"
        elif op not in {"start","exit","delete"}:
            raise ValueError("outside paper contract")
        elif active is None or active!=g:
            code=41
        elif op=="start":
            if phase!="CREATED":
                code=40
            elif value!="allow":
                code=43
            else:
                phase="RUNNING"
                starts.append([g,frozen])
        elif op=="exit":
            if phase!="RUNNING":
                code=40
            elif type(value) is not int or not 0<=value<=255:
                code=42
            else:
                phase="STOPPED"
                code=None
        elif phase!="STOPPED":
            code=40
        else:
            receipts.append([g,sorted(owned)])
            owned.clear()
            phase="ABSENT"
            active=frozen=None
        out.append([phase,code])
    return [out,draft,frozen,sorted(owned),["shared-calibration"],starts,receipts]

def cases():
    d=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for n,events,want in d:
        yield n,replay(events),want

if __name__=="__main__":
    rows=list(cases())
    for name,a,b in rows:
        print(name,json.dumps(a),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
