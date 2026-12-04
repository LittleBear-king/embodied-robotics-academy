"""Only synthetic input signatures and candidate receipts."""
from hashlib import sha256
from pathlib import Path
import json
FIXTURE=Path(__file__).with_name("cases.json")
GRAPH={"source":(),"configure":(),"compile":("source","configure"),
       "package":("compile",),"image":("package",),
       "doc_source":(),"doc_build":("doc_source",)}

def digest(data):
    return sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def signatures(fields):
    direct={}
    full={}
    for task,parents in GRAPH.items():
        direct[task]=digest([task,fields[task]])
        full[task]=digest([direct[task],{parent:full[parent] for parent in parents}])
    return direct,full

def candidate(task,key,row):
    if row is None:
        return "unknown"
    if row["owner"]!=task:
        return "foreign"
    if not row["exists"]:
        return "absent"
    if row["key"]!=key:
        return "wrong_key"
    if row["readable"] is None:
        return "unknown"
    return "match" if row["readable"] else "unavailable"

def changes(before,after):
    old_direct,old_full=signatures(before)
    direct,full=signatures(after)
    immediate=[n for n in GRAPH if old_direct[n]!=direct[n]]
    propagated=[n for n,ps in GRAPH.items() if any(old_full[p]!=full[p] for p in ps)]
    changed=[n for n in GRAPH if old_full[n]!=full[n]]
    return dict(direct=immediate,propagated=propagated,changed=changed,unchanged=[n for n in GRAPH if n not in changed])

def report():
    d=json.loads(FIXTURE.read_text())
    before=d["before"]
    after=before|d["patch"]
    old=signatures(before)[1]
    new=signatures(after)[1]
    receipts={n:dict(owner=n,key=old[n],exists=True,readable=True) for n in d["prior"]}
    for n in d["absent"]:
        receipts[n]=dict(owner=n,key=None,exists=False,readable=None)
    return changes(before,after)|dict(candidates={n:candidate(n,new[n],receipts.get(n)) for n in GRAPH},
                                      restored="not_tested",outputs_equal="not_tested")

if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True))
