from pathlib import Path
from fractions import Fraction as F
import json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
W={
 "far":("ready",None,2,5),"already":("ready",None,2,0),
 "reverse":("ready",None,2,5),"age_equal":("ready",None,3,5),
 "stale":("unknown","age",4,None),"stale_but_equal":("unknown","age",4,None),
 "future":("unknown","age",-1,None),"absent":("unknown","observation",None,None),
 "old_generation":("unknown","identity",None,None),"command_only":("unknown","observation",None,None),
 "bad_axis":("unknown","identity",None,None),"late_start":("unknown","age",4,None),
 "clock_unknown":("unknown","observation",None,None),"budget_fail":("blocked","entry-budget",2,None),
 "short":("ready",None,2,1),"ancient_receive":("unknown","age",20,None),
}
if set(d["raw"])!=set(W) or set(d["result"])!=set(W): raise SystemExit("case keys")
for k,(s,why,age,t) in W.items():
    a=d["raw"][k];b=d["result"][k]
    if (b["status"],b["reason"],b["age"],b["offset"])!=(s,why,age,t):
        raise SystemExit("qualification: "+k)
    e=b["entry"]
    if t is None:
        if e is not None: raise SystemExit("unauthorized entry: "+k)
        continue
    q,p=a["value"],a["first"]
    if e["first_pose_index"]!=t or e["naive_jump"]!=p-q:
        raise SystemExit("timeline: "+k)
    want=[F(q)] if t==0 else [F(q)+(p-q)*F(i*i*(3*t-2*i),t**3) for i in range(t+1)]
    if list(map(F,e["values"]))!=want: raise SystemExit("samples: "+k)
    if t and not (F(3*abs(p-q),2)<=2*t and F(3*abs(p-q),2)>2*(t-1)):
        raise SystemExit("minimal duration: "+k)
    if F(e["peak"])!=(F(3*abs(p-q),2*t) if t else 0):
        raise SystemExit("peak: "+k)
print("PASS BF054: 16 synthetic entries; evidence gates and exact minimal bridges")
