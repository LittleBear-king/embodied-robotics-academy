"""Synthetic reference marks and symmetric shell/core accounting."""
from pathlib import Path
from fractions import Fraction as F
from math import prod
import json,sys

def cases():
    b=dict(size=[40,30,20],scale=["1/1000","1/1000","1/1000"],
           marks=[[40,0,0],[0,30,0],[0,0,20]],reference_mm=[40,30,20],
           wall_mm=2,density=1200,fill="1/4",batch="toy-r1")
    mods={"base":{},"all_solid":{"fill":"1"},"empty_core":{"fill":"0"},
          "bad_scale":{"scale":["1","1","1"]},
          "double_scale":{"scale":["1/1000000"]*3},
          "one_axis":{"scale":["1/1000","1","1/1000"]},
          "missing_marks":{"reference_mm":None},
          "bad_mark":{"reference_mm":[41,30,20]},
          "old_scope":{"batch":"toy-r0"},
          "overfilled":{"fill":"5/4"},
          "negative_wall":{"wall_mm":-1},
          "no_cavity":{"wall_mm":10},
          "other_density":{"density":1000}}
    return {k:{**b,**v} for k,v in mods.items()}

def calc(r):
    def no(reason):return dict(status="withheld",reason=reason,physics=None)
    if r["batch"]!="toy-r1":return no("identity")
    if r["reference_mm"] is None:return no("missing-reference")
    s=list(map(F,r["scale"]))
    z=[sum((a*b)**2 for a,b in zip(v,s)) for v in r["marks"]]
    if z!=[F(x,1000)**2 for x in r["reference_mm"]]:return no("scale")
    g=[a*b for a,b in zip(r["size"],s)]
    t=F(r["wall_mm"],1000)
    c=[x-2*t for x in g]
    f=F(r["fill"])
    if t<0 or any(x<=0 for x in c) or not 0<=f<=1:return no("shell-core-domain")
    rho=r["density"]
    m,mc=rho*prod(g),rho*prod(c)
    ms,mf=m-mc,f*mc
    moment=lambda mass,dims: [mass*sum(dims[j]**2 for j in range(3) if j!=i)/12 for i in range(3)]
    top,core=moment(m,g),moment(mc,c)
    inertia=[a-(1-f)*b for a,b in zip(top,core)]
    return dict(status="ready",reason=None,physics=dict(
        size_m=list(map(str,g)),core_m=list(map(str,c)),
        shell_kg=str(ms),infill_kg=str(mf),total_kg=str(ms+mf),
        inertia_kg_m2=list(map(str,inertia))))

def main():
    r=cases();t=json.dumps(dict(raw=r,result={k:calc(v) for k,v in r.items()}),
                        sort_keys=True,indent=2)+"\n"
    if len(sys.argv)==1:print(t,end="")
    elif len(sys.argv)==3 and sys.argv[1]=="--new-dir":
        p=Path(sys.argv[2]);p.mkdir();(p/"report.json").write_text(t,encoding="utf8")
    else:raise SystemExit("usage: lab.py [--new-dir NEW_PATH]")
if __name__=="__main__":main()
