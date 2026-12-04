import argparse
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path
from math import isqrt


def check(ok,why):
    if not ok: raise SystemExit(why)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("report",type=Path)
    p.add_argument("--workshop",type=Path,required=True)
    args=p.parse_args()
    fixture=args.workshop.read_bytes()
    w=json.loads(fixture)
    r=json.loads(args.report.read_text())
    check(r["identity"]==hashlib.sha256(fixture).hexdigest() and r["batch"]==w["batch"],"identity mismatch")
    refs={
        "B01":("CHOSEN",["L"],"0"), "B02":("CHOSEN",["R"],"576/25"),
        "B03":("TIED",["L","R"],"16"), "B04":("CHOSEN",["M"],"16"),
        "B05":("FILTERED_EMPTY",[],None), "B06":("OUTSIDE",[],None),
        "B07":("OUTSIDE",[],None), "B08":("REPRESENTATION_UNSUPPORTED",[],None),
        "B09":("FILTERED_EMPTY",[],None), "B10":("CHOSEN",["M"],"26"),
        "B11":("CHOSEN",["R"],"16"), "B12":("OUTSIDE",[],None),
    }
    inputs={a["id"]:a for a in w["rows"]}
    check(len(inputs)==len(w["rows"])==len(refs) and set(inputs)==set(refs)==set(r["rows"]),"case IDs")
    a,b=w["lengths"]
    for key,(status,chosen,cost) in r["rows"].items():
        spec=inputs[key]
        x,y=spec["target"];nx,ny=spec["near"];rr=x*x+y*y
        check((status,[e[0] for e in chosen],cost)==refs[key],"fixed card mismatch")
        lo,hi=(a-b)**2,(a+b)**2
        if not lo<=rr<=hi:
            check(status=="OUTSIDE" and not chosen and cost is None,"annulus")
            continue
        dt=(hi-rr)*(rr-lo)
        permit=set(spec["allow"])&({"M"} if not dt else {"L","R"})
        if not permit:
            check(status=="FILTERED_EMPTY" and not chosen and cost is None,"filter before representation")
            continue
        if isqrt(dt)**2!=dt:
            check(status=="REPRESENTATION_UNSUPPORTED" and not chosen and cost is None,"representation")
            continue
        reflected={}
        for side,xi,yi in chosen:
            ex,ey=F(xi),F(yi)
            check(ex*ex+ey*ey==a*a and (x-ex)**2+(y-ey)**2==b*b,"circle residual")
            sign=x*ey-y*ex
            check(side==("L" if sign>0 else "R" if sign<0 else "M") and side in permit,"wrong branch")
            check((ex-nx)**2+(ey-ny)**2==F(cost),"cost mismatch")
            dot=x*ex+y*ey
            reflected[side]=(ex,ey)
            reflected[{"L":"R","R":"L","M":"M"}[side]]=(2*dot*x/rr-ex,2*dot*y/rr-ey)
        cmp={name:(ex-nx)**2+(ey-ny)**2 for name,(ex,ey) in reflected.items() if name in permit}
        check(set(cmp)==permit and F(cost)==min(cmp.values()) and
              set(e[0] for e in chosen)=={name for name,c in cmp.items() if c==F(cost)},"not optimal or incomplete tie")
    check(r["hardware"]=="NOT_RUN" and r["scope"]=="PUBLIC_SYNTHETIC_REPLAY"
          and r["path"]==r["real_workcell"]=="NOT_CHECKED","scope")
    print("ARM030: 12 paper workshop cases, independent checks, synthetic replay only")
