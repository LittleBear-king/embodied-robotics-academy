import json
from pathlib import Path

def validate(config):
    if config.get("root")!="paper-root" or config.get("cwd")!="paper-work":
        return 31
    if config.get("argv")!=["paper-preview","inspect"]:
        return 32
    env=config.get("env")
    if type(env) is not list or any(type(row) is not list or len(row)!=2
                                   or not all(isinstance(x,str) for x in row) for row in env):
        return 33
    keys=[k for k,_ in env]
    if len(set(keys))!=len(keys) or set(keys)!={"MODE","LOCALE"}:
        return 33
    if dict(env)!={"MODE":"demo","LOCALE":"paper"}:
        return 34
    return 0

def replay(config,events):
    phase="NEW"
    children={}
    used=set()
    codes={}
    receipt=None
    rows=[]
    for action,key,value in events:
        cmd=obs=None
        if action=="prepare":
            cmd=validate(config) if phase=="NEW" else 40
            if cmd==0:
                phase="READY"
        elif action=="launch":
            cmd=0 if phase in ("READY","ACTIVE") and key not in used else 40
            if cmd==0:
                phase="ACTIVE"
                used.add(key)
                children[key]="live"
        elif action=="exit":
            if children.get(key)!="live" or type(value) is not int or not 0<=value<=255:
                obs="IGNORED"
            else:
                obs="EXIT_SEEN"
                children[key]="unreaped"
                codes[key]=value
        elif action=="reap":
            cmd=0 if children.get(key)=="unreaped" else 40
            if cmd==0:
                del children[key]
        elif action=="stop":
            cmd=0 if phase in ("READY","ACTIVE") else 40
            if cmd==0:
                phase="DRAINING"
        elif action=="cleanup":
            cmd=0 if phase=="DRAINING" and not children else 40
            if cmd==0:
                phase="CLEAN"
                receipt=[sorted(codes),len(codes)]
        else:
            raise ValueError("OUTSIDE")
        rows.append([phase,cmd,obs,dict(children),dict(codes),receipt])
    return rows

def cases():
    d=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for label,patch,events,want in d["cases"]:
        rows=replay({**d["config"],**patch},events)
        yield label,[[[p,c,o] for p,c,o,*_ in rows], rows[-1][3:]],want

if __name__=="__main__":
    rows=list(cases())
    for n,a,b in rows:
        print(n,json.dumps(a,sort_keys=True),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
