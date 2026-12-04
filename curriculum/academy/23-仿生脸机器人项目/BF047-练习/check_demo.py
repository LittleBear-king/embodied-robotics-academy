import sys,json
from pathlib import Path
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
W={
"clear":([1,0,"closed","direct"],[[1,1]]),
"screen":([0,0,None,"occluded"],[]),
"not_labeled":([0,None,None,"unlabeled"],[]),
"missing":([None,None,None,"missing-frame"],[]),
"open_covered_inner":([1,0,"open","direct"],[]),
"one_contour":([0,0,None,"partial"],[]),
"small_open":([1,0,"closed","direct"],[[1,1]]),
"border":([1,0,None,"indeterminate-gap"],[]),
"wider":([1,0,"open","direct"],[]),
"negative_gap":([0,1,None,"invalid-gap"],[]),
"absent_gap":([0,1,None,"invalid-gap"],[]),
"reopen_unknown":([1,0,"closed","direct"],[]),
"run":([1,0,"closed","direct"],[[1,2]]),
"split":([1,0,"closed","direct"],[]),
"forged":([0,0,None,"inferred"],[]),
}
if any(set(d[k])!=set(W) for k in ("raw","masks","bursts")):
    raise SystemExit("case set mismatch")
for k,(center,want) in W.items():
    m=d["masks"][k]
    raw=d["raw"][k]
    if len(m)!=len(raw) or m[1]!=center or d["bursts"][k]!=want:
        raise SystemExit("fixed witness mismatch: "+k)
    for r,f in zip(raw,m):
        if r is None:
            if f!=[None,None,None,"missing-frame"]:
                raise SystemExit("missing record")
            continue
        q=r["gap"]
        can=r["contour"]=="visible" and isinstance(q,int) and q>=0
        state=("closed" if q in (0,1) else "open" if q and q>2 else None) if can else None
        if f[:3]!=[int(can),{"occluded":0,"visible":1}.get(r["inner"]),state]:
            raise SystemExit("mask predicate: "+k)
    s=[x[2] for x in m]
    spans=[[i,j] for i in range(1,len(s)-1) for j in range(i,len(s)-1)
           if s[i-1]==s[j+1]=="open" and all(v=="closed" for v in s[i:j+1])]
    if spans!=want:
        raise SystemExit("span enumeration: "+k)
print("PASS BF047: 15 synthetic clips; masks and complete blink spans checked")
