import json
from pathlib import Path

OWNED=["paper-root","paper-ticket"]

def replay(events):
    active={"A":"STOPPED"}
    seen={"A"}
    archived={}
    pending={}
    effects=0
    output=[]
    for typ,gen,token in events:
        status=None
        if typ=="register":
            if active or gen in seen:
                status="ORDER"
            else:
                seen.add(gen)
                active[gen]="RUNNING"
                status="REGISTERED"
        elif typ=="stop":
            if active.get(gen)=="RUNNING":
                active[gen]="STOPPED"
                status="STOPPED"
            else:
                status="ORDER"
        elif typ=="delete":
            if token in pending:
                status="PENDING" if pending[token]==gen else "CONFLICT"
            elif token in archived:
                status="REPLAY" if archived[token][0]==gen else "CONFLICT"
            elif gen not in active:
                status="STALE" if active else "NO_PROOF"
            elif gen in pending.values():
                status="OTHER_PENDING"
            elif active[gen]!="STOPPED":
                status="ORDER"
            else:
                pending[token]=gen
                status="ACCEPTED"
        elif typ=="confirm":
            if token in archived:
                status="REPLAY" if archived[token][0]==gen else "CONFLICT"
            elif token not in pending or pending[token]!=gen:
                status="UNMATCHED"
            else:
                del pending[token]
                del active[gen]
                archived[token]=[gen,list(OWNED)]
                effects+=1
                status="DONE"
        else:
            raise ValueError("outside paper protocol")
        output.append(status)
    return [output,active,pending,archived,effects,["shared-guide"]]

def cases():
    data=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for label,events,expected in data:
        yield label,replay(events),expected

if __name__=="__main__":
    rows=list(cases())
    for label,a,b in rows:
        print(label,json.dumps(a,sort_keys=True),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
