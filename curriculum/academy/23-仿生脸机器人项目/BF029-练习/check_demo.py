"""Independent fictional vectors and summary checks, without generator import."""
import csv
import sys
from pathlib import Path

AMBIENT = [20]*15 + [21]*15 + [22]
RISE = list(range(12)) + [12]*19
SUM = {
    "shell-only": (31,12,12,"flat-shell-window",0,"",0),
    "independent-low": (31,12,12,"flat-shell-window",31,38,0),
    "independent-high": (31,12,12,"flat-shell-window",31,49,0),
    "shell-gap": (28,12,12,"flat-shell-window",0,"",0),
    "wrong-placement": (20,12,"","unknown",0,"",0),
    "outside-session": (30,12,"","unknown",0,"",0),
}

def require(v,label):
    if not v:
        raise ValueError(label)

def check(d):
    def load(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    r=load("record")
    require(len(r)==186 and {(x["case"],x["minute"]) for x in r}==
            {(c,str(t)) for c in SUM for t in range(31)},"planned minute")
    for x in r:
        t=int(x["minute"]); c=x["case"]
        require(int(x["ambient_marks"])==AMBIENT[t],"ambient anchor")
        missing=(c=="shell-gap" and 18<=t<=20) or (c=="outside-session" and t==30)
        require(x["shell_marks"]==("" if missing else str(AMBIENT[t]+RISE[t])),"shell raw")
        require(x["placement"]==("mount-B" if c=="wrong-placement" and t>=20 else "shell-A"),"placement")
        if c=="independent-low":
            add=([0,1,2,3]+[4]*27)[t]
        elif c=="independent-high":
            add=(list(range(15))+[15]*16)[t]
        else:
            add=None
        require(x["internal_marks"]==("" if add is None else str(AMBIENT[t]+RISE[t]+add)),"internal witness")
    report=load("summary")
    require(len(report)==6 and {x["case"] for x in report}==set(SUM),"plan roster")
    for x in report:
        require(x["effects"]=="0","action boundary")
        actual=tuple(x[k] for k in ("shell_observed","max_shell_rise_seen","shell_endpoint_rise",
                                   "shell_25_30","internal_observed","internal_max_seen","effects"))
        require(actual==tuple(map(str,SUM[x["case"]])),"summary scope")
    return len(r)

if __name__=="__main__":
    print("Verified BF029",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "planned time slots and six summaries.")
