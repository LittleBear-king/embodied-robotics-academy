from pathlib import Path
import json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
E={"neutral":("pass",[],[0,0,0,0,0]),"smile":("pass",[],[2,2,0,0,0]),
   "surprise":("pass",[],[0,0,2,3,2]),"upper_limits":("pass",[],[4,4,1,1,1]),
   "one_corner":("fail",["right_corner","symmetry"],[2,0,0,0,0]),
   "asymmetric":("fail",["symmetry"],[2,4,0,0,0]),
   "missing_corner":("unknown",["missing:right_corner"],[2,None,0,0,0]),
   "negative":("fail",["left_corner","symmetry"],[-2,2,0,0,0]),
   "gape_without_jaw":("fail",["jaw_mark"],[0,0,2,3,0]),
   "jaw_without_gap":("fail",["aperture"],[0,0,2,0,2]),
   "drift_neutral":("fail",["brow"],[0,0,1,0,0]),
   "foreign_reference":("unknown",["scope"],None),
   "orientation_unknown":("unknown",["orientation"],None),
   "hold_from_request":("unknown",["request-only"],None)}
if set(d["raw"])!=set(E) or set(d["result"])!=set(E): raise SystemExit("case identities")
for k,(s,e,v) in E.items():
    if d["result"][k]!=dict(status=s,errors=e,delta=v): raise SystemExit("witness: "+k)
    if v is not None:
        r=d["raw"][k]
        if any((x is None)!=(z is None) or (x is not None and y+z!=x)
               for x,y,z in zip(r["values"],r["reference"],v)):
            raise SystemExit("inverse check: "+k)
print("PASS BF051: 14 synthetic cards, fixed classifications, inverse arithmetic")
