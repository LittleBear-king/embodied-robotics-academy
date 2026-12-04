from pathlib import Path
import json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text());raw,res=d["raw"],d["result"]
R={"lost_cut":"tree-cycle","duplicate_cut":"cut-identity","cut_wrong_anchor":"anchor-reference",
   "fixed_wrong_offset":"fixed-reference","hidden_hinge":"collapsed-joint","wrong_drive":"transmission",
   "no_slider":"tree-disconnected","no_root":"root"}
K=set(R)|{"baseline","remesh","other_cut"}
if set(raw)!=K or set(res)!=K:raise SystemExit("case set")
base=res["baseline"]
if base["groups"]!={"A":["A","A2"],"B":["B"],"C":["C"],"COVER":["COVER","G"],"D":["D"]}:
    raise SystemExit("components")
if res["remesh"]!=base or res["other_cut"]["edges"]!=base["edges"]:
    raise SystemExit("invariance")
if base["parent"]!={"A":["COVER","ga"],"B":["A","ab"],"C":["B","bc"],"COVER":None,"D":["COVER","gd"]}:
    raise SystemExit("tree")
if res["other_cut"]["parent"]!={"A":["COVER","ga"],"B":["C","bc"],"C":["COVER","cg"],"COVER":None,"D":["COVER","gd"]}:
    raise SystemExit("alternate tree")
if base["edges"]["cg"]!=["C","COVER","hinge",[0,0],[5,-1]]:raise SystemExit("cut witness")
for name in ("baseline","remesh","other_cut"):
    z=res[name];o=raw[name]["origins"]
    if z["status"]!="ready" or set(z["cut"])!={"ab" if name=="other_cut" else "cg"}:raise SystemExit("cut")
    for s,parts in z["groups"].items():
        for q in parts:
            if [i+j for i,j in zip(o[s],z["local_parts"][q])]!=o[q]:raise SystemExit("part transform")
    for n,(a,b,k,aa,bb) in z["edges"].items():
        u,v,_,au,av=raw[name]["joints"][n]
        pts={(o[a][0]+aa[0],o[a][1]+aa[1]),(o[b][0]+bb[0],o[b][1]+bb[1]),
             (o[u][0]+au[0],o[u][1]+au[1]),(o[v][0]+av[0],o[v][1]+av[1])}
        if len(pts)!=1:raise SystemExit("anchor lift")
for n,why in R.items():
    if res[n]!=dict(status="reject",reason=why):raise SystemExit("reject: "+n)
print("PASS BF061: five rigid components, alternate cut, 11 synthetic cases")
