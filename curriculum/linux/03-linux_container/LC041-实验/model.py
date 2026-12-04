import json
from pathlib import Path

OK=0
ORDER=40
IDENTITY=41
SCHEMA=42

def valid(c):
    return set(c)=={"version","root","program","readonly"} and (
        c["version"]=="paper-1" and c["root"]=="paper-root" and
        c["program"]=="paper-preview" and type(c["readonly"]) is bool)

def replay(config,events):
    phase="ABSENT"
    ident=None
    exit_code=None
    receipt=None
    used=set()
    out=[]
    for event,generation,value in events:
        command=None
        observation=None
        if event=="create":
            if phase!="ABSENT":
                command=ORDER
            elif generation in used:
                command=IDENTITY
            elif not valid(config):
                command=SCHEMA
            else:
                used.add(generation)
                ident=generation
                exit_code,receipt=None,None
                phase="CREATED"
                command=OK
        elif event in ("start","delete","state"):
            expected={"start":"CREATED","delete":"STOPPED","state":phase}[event]
            if ident is None or generation!=ident:
                command=IDENTITY
            elif phase!=expected:
                command=ORDER
            else:
                command=OK
                if event=="start":
                    phase="RUNNING"
                if event=="delete":
                    receipt=[ident,"recycled-paper-token"]
                    phase,ident="ABSENT",None
                if event=="state":
                    observation=phase
        elif event=="exit":
            if generation!=ident or ident is None:
                observation="STALE"
            elif phase!="RUNNING" or type(value) is not int or not 0<=value<=255:
                observation="REJECTED"
            else:
                phase="STOPPED"
                exit_code=value
                observation="RECORDED"
        else:
            raise ValueError("event outside paper vocabulary")
        out.append([phase,command,observation,exit_code,receipt])
    return out

def cases():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for n,change,events,want in data["cases"]:
        yield n,replay({**data["config"],**change},events),want

if __name__=="__main__":
    rows=list(cases())
    for name,a,b in rows:
        print(name,json.dumps(a),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
