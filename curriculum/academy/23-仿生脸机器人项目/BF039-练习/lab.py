"""Purely synthetic dependency migration; no device, external reads, or application endpoints."""
import argparse
import csv
from pathlib import Path

BASE=("drive-I","axis-X","mount-A","skin-A","view-A")
CASES={
 "no-change":(BASE,True,True),
 "skin-swap":(("drive-I","axis-X","mount-A","skin-B","view-A"),True,True),
 "skin-same-name-unattested":(BASE,True,False),
 "drive-replaced":(("drive-II","axis-X","mount-A","skin-A","view-A"),True,True),
 "mount-shift":(("drive-I","axis-X","mount-B","skin-A","view-A"),True,True),
 "camera-shift":(("drive-I","axis-X","mount-A","skin-A","view-B"),True,True),
 "identity-missing":((None,"axis-X","mount-A","skin-B","view-A"),False,True),
 "axis-swap":(("drive-I","axis-Y","mount-A","skin-A","view-A"),True,True),
 "identity-unattested":(BASE,False,True),
 "both-swap":(("drive-II","axis-X","mount-A","skin-B","view-A"),True,True),
}
DEPS={
 "motor-id":(0,), "axis-binding":(0,1,2),
 "skin-response":(0,1,2,3), "image-projection":(2,3,4),
 "combined-certificate":(0,1,2,3,4),
}

def plan(config,identity,skin):
    for name,indexes in DEPS.items():
        if any(config[i] is None for i in indexes) or (0 in indexes and not identity) or (3 in indexes and not skin):
            yield name,"unknown","missing-identity-witness"
        elif any(config[i]!=BASE[i] for i in indexes):
            changed="+".join(("drive","axis","mount","skin","view")[i] for i in indexes if config[i]!=BASE[i])
            yield name,"invalidate",changed
        else:
            yield name,"carry-paper","unchanged-applicable"

def export(d):
    d.mkdir(exist_ok=False)
    for name,h,r in (
      ("candidates",("case","drive","axis","mount","skin","view","drive_attested","skin_attested"),
       ((case,*cfg,int(i),int(s)) for case,(cfg,i,s) in CASES.items())),
      ("migration",("case","asset","verdict","reason","effects"),
       ((case,*r,0) for case,args in CASES.items() for r in plan(*args))),
    ):
        with (d/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(h);w.writerows(r)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir:
        export(a.new_dir)
    print("BF039: 10 fictional candidate revisions, 50 asset decisions; no actual asset or hardware.")
