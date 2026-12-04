from pathlib import Path
from itertools import product
import json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
x=json.loads(p.read_text())
E={
"close_a":("seal","pass","C1 C2 C3",None),"close_b":("seal","pass","C1 C2 C3",None),
"close_c":("seal","pass","C1 C2 C3",None),"spread":("spread","pass","W1 W2",None),
"open":("open","pass","A1 A2",None),"rounded":("round","pass","R1 R2",None),
"contact":("lip-edge","pass","T1 T2",None),"edge_missing":("lip-edge","unknown",None,"evidence"),
"edge_false":("lip-edge","fail","","geometry"),"rounded_without_roundness":("round","fail","","geometry"),
"occluded_gap":("seal","unknown",None,"evidence"),"stale_protocol":(None,"unknown",None,"protocol"),
"unknown_symbol":(None,"unknown",None,"unmapped"),"pause":(None,"unknown",None,"unmapped"),
"not_front":("open","unknown",None,"evidence"),"boundary":("spread","pass","W1 W2",None),
}
if set(x["raw"])!=set(E) or set(x["results"])!=set(E): raise SystemExit("case set")
if x["protocol"]!="toy-symbols/v1": raise SystemExit("mapping provenance")
M={}
for k,(a,b,c,d) in x["cards"].items():
    for v in product(*(range(y[0],y[1]+1) for y in (a,b,c)),[d]):
        if v in M: raise SystemExit("card collision")
        M[v]=k
if len(M)!=72: raise SystemExit("finite support changed")
for k,(a,b,c,e) in E.items():
    if x["results"][k]!=dict(target=a,status=b,candidates=c.split() if c is not None else None,reason=e):
        raise SystemExit("fixed witness: "+k)
    if c is not None:
        chosen=M.get(tuple(x["raw"][k]["geometry"]))
        cand=sorted(t for t,v in x["dictionary"].items() if v==chosen)
        if cand!=c.split(): raise SystemExit("inverse set: "+k)
print("PASS BF055: 16 synthetic records and 72 disjoint card-grid vectors")
