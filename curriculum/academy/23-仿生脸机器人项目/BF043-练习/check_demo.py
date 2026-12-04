"""Independent finite paper witnesses, no generator imports."""
import csv,sys
from pathlib import Path

A="0/u/yes 1/u/yes 2/u/yes"
B="0/u/yes _/m/no 2/u/yes"
C="_/m/no _/m/no _/m/no"
SPEC={
 "clean":(A,A,"111 111 3 both-complete"),
 "semantic-soft":("0/u/yes 2/i/no 4/i/no",A,"100 111 1 marker-only-complete"),
 "marker-slip":(A,"0/u/yes 1/u/yes 4/a/no","111 110 2 landmark-only-complete"),
 "occluded-both":(B,B,"101 101 2 no-complete-route"),
 "semantic-gap":(B,A,"101 111 2 marker-only-complete"),
 "mark-gap":(A,B,"111 101 2 landmark-only-complete"),
 "disagree-valid":(A,"0/u/yes 1/u/yes 3/u/yes","111 111 3 pair-disagrees"),
 "wrong-scope":(A,"0/w/no 1/u/yes 2/w/no","111 010 1 landmark-only-complete"),
 "side-slip":(A,"0/u/yes 1/a/no 2/a/no","111 100 1 landmark-only-complete"),
 "both-unseen":(C,C,"000 000 0 no-complete-route"),
}
E=dict(u="usable",i="interpolated-only",a="attachment-unverified",m="missing",w="wrong-scope")
def require(ok,label):
    if not ok: raise ValueError(label)
def check(d):
    def rd(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    pts=rd("points"); segs=rd("segments")
    keys={(case,route,str(t)) for case in SPEC for route in ("landmark","skin-mark") for t in range(3)}
    require(len(pts)==60 and {(r["segment"],r["route"],r["tick"]) for r in pts}==keys,"point roster")
    require(len(segs)==10 and {r["segment"] for r in segs}==set(SPEC),"segment roster")
    for r in pts:
        k=0 if r["route"]=="landmark" else 1
        v,q,a=SPEC[r["segment"]][k].split()[int(r["tick"])].split("/")
        require((r["candidate"] or "_",r["evidence"],r["adopted"])==(v,E[q],a),"point evidence")
    for r in segs:
        require(r["effects"]=="0","action boundary")
        require(" ".join(r[k] for k in ("landmark_mask","marker_mask","paired","state"))==SPEC[r["segment"]][2],"segment evidence")
    return len(pts)
if __name__=="__main__":
    print("Verified",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic point slots and ten segment decisions.")
