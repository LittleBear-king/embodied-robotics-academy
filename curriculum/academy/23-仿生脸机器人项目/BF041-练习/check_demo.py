"""Independent expected camera cards; no generator imports."""
import csv,sys
from pathlib import Path

KEY={
 "base":("-2 2 0 1 4 8 current","paper-only 1 0"),
 "head-shift":("-2 2 0 4 4 8 current","paper-only 1 3"),
 "zoom-only":("-4 4 0 2 4 8 current","paper-only 2 0"),
 "zoom-head":("-4 4 0 8 4 8 current","paper-only 2 3"),
 "exposure-only":("-2 2 0 1 8 12 current","paper-only 1 0"),
 "camera-offset":("1 5 3 4 4 8 current","paper-only 1 0"),
 "lost-scale":("_ _ 0 4 4 8 current","missing-scale _ _"),
 "clipped-contrast":("-2 2 0 4 12 12 current","contrast-unresolved 1 _"),
 "wrong-plane":("-2 2 0 4 4 8 other-plane","inapplicable-plane _ _"),
 "missing-fixed-anchor":("-2 2 _ 4 4 8 no-anchor","missing-fixed-anchor 1 _"),
}

def require(ok,label):
    if not ok: raise ValueError(label)

def check(d):
    def rows(name):
        with (d/(name+".csv")).open(newline="") as f:
            rr=list(csv.DictReader(f))
        require(len(rr)==10 and {r["case"] for r in rr}==set(KEY),"roster")
        return {r["case"]:r for r in rr}
    a=rows("markers"); b=rows("decisions")
    for k,(x,y) in KEY.items():
        require(b[k]["effects"]=="0","action boundary")
        require(" ".join(a[k][f] or "_" for f in ("scale_left","scale_right","fixed","head","dark","bright","scope"))==x,"marker witness")
        require(" ".join(b[k][f] or "_" for f in ("state","scale","relative_shift"))==y,"qualified result")
    require(a["head-shift"]["head"]==a["camera-offset"]["head"] and
            b["head-shift"]["relative_shift"]!=b["camera-offset"]["relative_shift"],"pixel alias")
    return len(a)

if __name__=="__main__":
    print("Verified",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "fixed-camera synthetic cards.")
