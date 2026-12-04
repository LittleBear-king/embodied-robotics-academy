from pathlib import Path
from fractions import Fraction as F
import json,sys
p=Path(sys.argv[1]) if len(sys.argv)==2 else Path(__file__).with_name("demo")/"report.json"
d=json.loads(p.read_text())
E={
"linear":("pass",[],["2","2"],3),"smooth":("pass",[],["3","3"],3),
"extended":("pass",[],["2","2"],3),"squeezed":("fail",["hold"],["12/5","12/5"],1),
"asymmetric":("fail",["speed"],["4","12/5"],3),"zero_hold":("fail",["hold"],["3","3"],0),
"zero_ramp":("invalid",["window"],None,None),"reversed":("invalid",["window"],None,None),
"too_small":("fail",["closure-target"],["21/8","21/8"],3),
"no_dwell_receipt":("unknown",["missing-boundary"],None,None),
}
if set(d["raw"])!=set(E) or set(d["result"])!=set(E): raise SystemExit("witness set")
for k,(s,why,peaks,hold) in E.items():
    r=d["result"][k]
    if r["status"]!=s or r["reasons"]!=why: raise SystemExit("status: "+k)
    a=r["details"]
    if peaks is None:
        if a is not None: raise SystemExit("uncertain admitted")
        continue
    if (a["speed_peak"],a["plateau"])!=(peaks,hold): raise SystemExit("metric: "+k)
    st,dn,up,en,amp,mode=d["raw"][k]
    ds=(dn-st,en-up)
    if len(a["samples"])!=2: raise SystemExit("ramps")
    for j,path in enumerate(a["samples"]):
        exact=([0,F(1,4),F(1,2),F(3,4),1] if mode=="linear"
               else [0,F(5,32),F(1,2),F(27,32),1])
        if len(path)!=5: raise SystemExit("sample count")
        peaks_by_sampling=[]
        for i,(u,x,v) in enumerate(path):
            if F(u)!=F(i,4) or F(x)/amp!=(exact[i] if j==0 else 1-exact[i]):
                raise SystemExit("milestone: "+k)
            expect=F(amp,ds[j])*(1 if mode=="linear" else F(3,2)-6*(F(i,4)-F(1,2))**2)
            if F(v)!=expect*(-1 if j else 1): raise SystemExit("derivative: "+k)
            peaks_by_sampling.append(abs(F(v)))
        if max(peaks_by_sampling)!=F(peaks[j]): raise SystemExit("peak candidate")
    if a["close_joins"]!=[a["samples"][0][-1][2],a["samples"][1][0][2]]:
        raise SystemExit("join: "+k)
print("PASS BF053: 10 synthetic curves, exact checkpoints and independent derivatives")
