"""Independent migration oracle, no generator imports."""
import csv,sys
from pathlib import Path

BASE="drive-I axis-X mount-A skin-A view-A 1 1"
CASES={
 "no-change":(BASE,"CCCCC"),
 "skin-swap":(BASE.replace("skin-A","skin-B"),"CCsss"),
 "skin-same-name-unattested":(BASE[:-1]+"0","CCuuu"),
 "drive-replaced":(BASE.replace("drive-I ","drive-II "),"dddCd"),
 "mount-shift":(BASE.replace("mount-A","mount-B"),"Cmmmm"),
 "camera-shift":(BASE.replace("view-A","view-B"),"CCCvv"),
 "identity-missing":("_ axis-X mount-A skin-B view-A 0 1","uuusu"),
 "axis-swap":(BASE.replace("axis-X","axis-Y"),"CaaCa"),
 "identity-unattested":(BASE[:-3]+"0 1","uuuCu"),
 "both-swap":(BASE.replace("drive-I ","drive-II ").replace("skin-A","skin-B"),"ddBsB"),
}
ASSETS=("motor-id","axis-binding","skin-response","image-projection","combined-certificate")
RULE={"C":("carry-paper","unchanged-applicable"),"u":("unknown","missing-identity-witness"),
      **{k:("invalidate",v) for k,v in zip("dsavmB",("drive","skin","axis","view","mount","drive+skin"))}}

def require(ok,label):
    if not ok:
        raise ValueError(label)

def check(d):
    def read(name):
        with (d/(name+".csv")).open(newline="") as f:
            return list(csv.DictReader(f))
    c=read("candidates")
    require(len(c)==10 and {r["case"] for r in c}==set(CASES),"candidate roster")
    for r in c:
        actual=" ".join(r[k] or "_" for k in ("drive","axis","mount","skin","view","drive_attested","skin_attested"))
        require(actual==CASES[r["case"]][0],"candidate evidence")
    m=read("migration")
    require(len(m)==50 and {(r["case"],r["asset"]) for r in m}==
            {(case,asset) for case in CASES for asset in ASSETS},"asset roster")
    for r in m:
        require(r["effects"]=="0","action boundary")
        tag=CASES[r["case"]][1][ASSETS.index(r["asset"])]
        require((r["verdict"],r["reason"])==RULE[tag],"migration rule")
    return len(m)

if __name__=="__main__":
    print("Verified",check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name("demo")),
          "synthetic migration decisions.")
