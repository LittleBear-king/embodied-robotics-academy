import json
from pathlib import Path

NODES={
 "base":(8,()),
 "mid":(3,("base",)),
 "a":(2,("mid",)),
 "b":(4,("mid",)),
 "scratch":(1,())
}
ROOTS={"view-A":"a","view-B":"b","lease":"mid"}

def reach(roots,live):
    seen=set()
    todo=list(roots.values())
    while todo:
        child=todo.pop()
        if child not in live:
            raise ValueError("BROKEN_REFERENCE")
        if child not in seen:
            seen.add(child)
            todo+=NODES[child][1]
    return seen

def replay(events):
    live=set(NODES)
    roots=dict(ROOTS)
    pending={}
    receipts=[]
    credit=0
    for action,key in events:
        if action=="release" and key in ROOTS:
            state="RELEASED" if key in roots else "NO_ROOT"
            roots.pop(key,None)
        elif action=="collect" and key in NODES:
            if key not in live:
                state="ALREADY"
            elif key in reach(roots,live):
                state="PINNED"
            elif any(key in NODES[x][1] for x in live):
                state="DEPENDENT"
            else:
                state="QUEUED"
                live.remove(key)
                pending[key]=NODES[key][0]
        elif action=="ack" and key in NODES:
            if key in pending:
                state="CREDITED"
                credit+=pending.pop(key)
            else:
                state="NO_PENDING"
        else:
            raise ValueError("INPUT")
        receipts.append([state,sorted(live),sorted(reach(roots,live)),sorted(pending),credit])
    return receipts

def cases():
    rows=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
    for label,events,want in rows:
        try:
            history=replay(events)
            got=[[r[0] for r in history],history[-1][1:]] if history else [[],[]]
        except ValueError as e:
            got=str(e)
        yield label,got,want

if __name__=="__main__":
    rows=list(cases())
    for n,a,b in rows:
        print(n,json.dumps(a),"PASS" if a==b else "FAIL")
    raise SystemExit(any(a!=b for _,a,b in rows))
