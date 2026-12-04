"""Independent, hand-enumerated geometric witnesses."""
import csv,sys
from pathlib import Path

KEY={
 "base":("0 3 frontal","0 0 paper-horizontal"),
 "slide":("4 7 frontal","0 0 paper-horizontal"),
 "local-move":("0 5 frontal","2 2 paper-horizontal"),
 "slide-local":("4 9 frontal","2 2 paper-horizontal"),
 "yaw-static":("0 9/5 rotated","-6/5 _ rotated"),
 "yaw-hidden":("0 19/5 rotated","4/5 _ rotated"),
 "yaw-unknown":("0 19/5 pose-unknown","4/5 _ pose-unknown"),
 "anchor-slip":("2 3 wrong-anchor","-2 _ wrong-anchor"),
 "lost-anchor":("_ 9 no-anchor","_ _ missing"),
 "lost-target":("4 _ no-target","_ _ missing"),
}
def require(ok,label):
    if not ok: raise ValueError(label)
def check(d):
    def rd(name):
        with (d/(name+".csv")).open(newline="") as f:
            a=list(csv.DictReader(f))
        require(len(a)==10 and {r["case"] for r in a}==set(KEY),"roster")
        return {r["case"]:r for r in a}
    p=rd("projection");a=rd("assessment")
    for case,(x,y) in KEY.items():
        require(a[case]["effects"]=="0","action boundary")
        require(" ".join(p[case][k] or "_" for k in ("anchor_x","target_x","certificate"))==x,"point identity")
        require(" ".join(a[case][k] or "_" for k in ("projected_delta","qualified_horizontal","state"))==y,"projection boundary")
    return len(a)
if __name__=="__main__":
    print("Verified",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic projection cards.")
