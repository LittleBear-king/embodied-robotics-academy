"""Independent fixed geometry oracle; no imports from the generator."""
import csv,sys
from pathlib import Path
KEY={
 "front-A":("10 14 _ _ _ _ front-only","front-only _ _ _"),
 "front-B":("10 14 _ _ _ _ front-only","front-only _ _ _"),
 "side-A":("10 14 7 11 _ _ current","side-only 4 _ 4"),
 "side-B":("10 14 7 15 _ _ current","side-only 8 _ 8"),
 "depth-A":("10 14 _ _ 60 56 current","depth-only _ 4 4"),
 "depth-B":("10 14 _ _ 60 52 current","depth-only _ 8 8"),
 "rigid-shift":("10 14 17 21 50 46 current","paired 4 4 4"),
 "bad-pair":("10 14 7 15 _ _ wrong-identity","wrong-identity _ _ _"),
 "asynchronous":("10 14 7 15 _ _ wrong-tick","wrong-tick _ _ _"),
 "side-occluded":("10 14 7 _ _ _ current","no-valid-depth _ _ _"),
 "invalid-depth":("10 14 _ _ 60 0 current","no-valid-depth _ _ _"),
 "both-agree":("10 14 7 15 60 52 current","paired 8 8 8"),
 "both-conflict":("10 14 7 15 60 56 current","conflict 8 4 _"),
 "wrong-scale":("10 14 7 15 _ _ bad-scale","bad-scale _ _ _"),
 "measured-zero":("10 14 7 7 60 60 current","paired 0 0 0"),
}
def require(ok,label):
    if not ok: raise ValueError(label)
def check(d):
    def rows(name):
        with (d/(name+".csv")).open(newline="") as f:
            items=list(csv.DictReader(f))
        require(len(items)==15 and {r["case"] for r in items}==set(KEY),"roster")
        return {r["case"]:r for r in items}
    raw=rows("witness"); out=rows("result")
    for name,(a,b) in KEY.items():
        require(out[name]["effects"]=="0","action boundary")
        require(" ".join(raw[name][k] or "_" for k in ("front_anchor_x","front_target_x","side_anchor_mm",
            "side_target_mm","range_anchor_mm","range_target_mm","scope"))==a,"raw witness")
        require(" ".join(out[name][k] or "_" for k in ("state","side_mm","depth_mm","protrusion_mm"))==b,"decision")
    for k in ("front_anchor_x","front_target_x"):
        require(len({raw[name][k] for name in ("front-A","front-B","side-A","side-B","depth-A","depth-B")})==1,"same front")
    return len(out)
if __name__=="__main__":
    print("Verified",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "virtual depth cards.")
