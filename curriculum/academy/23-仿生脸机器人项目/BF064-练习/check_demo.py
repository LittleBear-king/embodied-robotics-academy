from pathlib import Path
from fractions import Fraction as F
import json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
keys={"closed","frozen","offset","within_bound","lag","wrong_epoch","missing_pose",
      "bad_axis","commanded_passive","bad_unit_vector","wrong_scope"}
if set(d["raw"])!=keys or set(d["result"])!=keys:raise SystemExit("case keys")
R={"closed":[0]*5,"frozen":[0,F(8,5),F(16,5),8,F(8,5)],
   "offset":[1]*5,"within_bound":[F(1,16)]*5,
   "lag":[0,F(8,5),F(8,25),F(8,5),F(64,5)],
   "wrong_epoch":[0,0,None,0,0],"missing_pose":[0,0,0,None,0],
   "bad_axis":[None]*5,"commanded_passive":[None]*5,
   "bad_unit_vector":[0,0,0,0,None],"wrong_scope":[None]*5}
B={"wrong_epoch":"pairing","missing_pose":"pairing","bad_axis":"structure",
   "commanded_passive":"structure","bad_unit_vector":"unit-direction","wrong_scope":"structure"}
for k,v in R.items():
    rr=d["raw"][k];zz=d["result"][k]
    if len(zz)!=5 or [row["pose"] for row in rr["rows"]]!=list(range(5)):raise SystemExit("pose sequence")
    for i,(u,z) in enumerate(zip(v,zz)):
        if u is None:
            if z!=dict(status="unknown",reason=B[k],residual=None,norm_squared=None):raise SystemExit("gate: "+k)
            continue
        if F(z["norm_squared"])!=u or z["status"]!=("in-bound" if u<=F(1,16) else "out-of-bound"):
            raise SystemExit("norm or boundary: "+k)
        a,b=(list(map(F,rr["rows"][i][q])) for q in ("left","right"))
        transformed=[F(rr["lower_right"][j])+rr["right_arm"]*b[j]+F(z["residual"][j])
                     -F(rr["bar"][j])-F(rr["lower_left"][j]) for j in range(2)]
        if transformed!=[rr["left_arm"]*x for x in a]:raise SystemExit("inverse witness: "+k)
print("PASS BF064: 11 synthetic cards, 55 pose rows, exact residual and evidence gates")
