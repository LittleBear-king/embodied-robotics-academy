from pathlib import Path
import json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
E={
"normal":("matched",None,6,6,3,6,0),"spool_only":("spool-only",None,6,6,0,0,0),
"joint_only":("joint-no-target",None,6,6,3,0,-6),
"wrong_direction":("disagree",None,6,6,3,-6,-12),
"too_small":("disagree",None,6,6,3,4,-2),
"no_joint":("unknown","missing",6,6,None,None,None),
"no_body":("unknown","missing",6,6,3,None,None),
"wrong_body":("unknown","identity",6,6,3,None,None),
"wrong_epoch":("unknown","identity",6,6,3,None,None),
"wrong_slot":("unknown","body-qualification",6,6,3,None,None),
"derived_body":("unknown","body-qualification",6,6,3,None,None),
"world_wrong":("unknown","identity",6,6,3,None,None),
"legitimate_zero":("stationary-control",None,0,0,0,0,0),
"reverse":("matched",None,-6,-6,-3,-6,0),
"receipt_missing":("unknown","receipt",6,6,3,None,None),
"spool_unknown":("unknown","missing",6,None,3,None,None),
}
keys=("state","reason","request","spool","joint","body","model_residual")
if set(d["raw"])!=set(E) or set(d["result"])!=set(E):raise SystemExit("case keys")
for k,v in E.items():
    if tuple(d["result"][k][q] for q in keys)!=v:raise SystemExit("fixed witness: "+k)
    b=v[5]
    if b is not None:
        r=d["raw"][k]
        x0=r["body"][0]-r["root"][0]
        x1=r["body"][1]-r["root"][1]
        if x0+b!=x1 or b!=2*v[4]+v[6]:raise SystemExit("root-relative witness")
if any(d["raw"][k]["body"][0]==d["raw"][k]["body"][1] for k in ("spool_only","legitimate_zero")):
    raise SystemExit("common motion control")
print("PASS BF066: 16 synthetic cases with independent root-relative reconstruction")
