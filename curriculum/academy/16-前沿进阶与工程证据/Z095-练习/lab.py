import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

QUERIES=("A","AB","BC","CD","ABCD")
PROFILES=((-1,0),(1,2),(2,3))

def evaluate(task,use,identity,method,epoch,independent,brange):
    offered={"A":(0,1),"B":brange}
    scope=[]
    missing=[]
    contrary=[]
    if use!="paper":
        status="physical_source_absent"
    elif not identity:
        status="wrong_identity"
    elif not method:
        status="wrong_method"
    elif not epoch:
        status="wrong_epoch"
    elif not independent:
        status="no_independent_reference"
    else:
        scope=sorted(set(task)&offered.keys())
        missing=sorted(set(task)-offered.keys())
        contrary=[k for k in scope if offered[k][1]<-1 or offered[k][0]>1]
        if contrary:
            status="contradicted"
        elif not scope:
            status="outside"
        elif missing:
            status="partial"
        elif all(-1<=offered[k][0]<=offered[k][1]<=1 for k in scope):
            status="supported"
        else:
            status="unknown"
    return dict(offered={k:list(v) for k,v in offered.items()},status=status,
                admissible=scope,missing_in_admissible_scope=missing,contrary=contrary)

def report():
    rows=[]
    for task,use,i,m,t,d,b in product(QUERIES,("paper","physical"),*( [(False,True)]*4 ),PROFILES):
        rows.append(dict(task=task,use=use,identity=i,method=m,epoch=t,independent=d,**evaluate(task,use,i,m,t,d,b)))
    return dict(version="Z095.paper.1",rows=rows,counts=dict(Counter(r["status"] for r in rows)))

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: lab.py NEW_DIRECTORY")
    p=Path(sys.argv[1]); p.mkdir()
    (p/"report.json").write_text(json.dumps(report(),sort_keys=True,indent=2)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
