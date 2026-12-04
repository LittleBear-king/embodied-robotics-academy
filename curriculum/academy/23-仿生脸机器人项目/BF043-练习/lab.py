"""Fictional track candidates only; no image inputs or real detectors."""
import argparse
import csv
from pathlib import Path

DATA={
 "clean":(("012","ccc"),("012","ccc")),
 "semantic-soft":(("024","chh"),("012","ccc")),
 "marker-slip":(("012","ccc"),("014","ccs")),
 "occluded-both":(("0_2","cxc"),("0_2","cxc")),
 "semantic-gap":(("0_2","cxc"),("012","ccc")),
 "mark-gap":(("012","ccc"),("0_2","cxc")),
 "disagree-valid":(("012","ccc"),("013","ccc")),
 "wrong-scope":(("012","ccc"),("012","oco")),
 "side-slip":(("012","ccc"),("012","css")),
 "both-unseen":(("___","xxx"),("___","xxx")),
}
WHY={"c":"usable","h":"interpolated-only","s":"attachment-unverified","x":"missing","o":"wrong-scope"}

def export(d):
    d.mkdir(exist_ok=False)
    raw=[]; verdict=[]
    for case,tracks in DATA.items():
        masks=[]
        good_values=[]
        for route,(values,flags) in zip(("landmark","skin-mark"),tracks):
            picked={}
            for k,(value,flag) in enumerate(zip(values,flags)):
                accepted=flag=="c" and value!="_"
                if accepted: picked[k]=int(value)
                raw.append((case,route,k,value if value!="_" else "",WHY[flag],"yes" if accepted else "no"))
            masks.append("".join("1" if k in picked else "0" for k in range(3)))
            good_values.append(picked)
        a,b=good_values
        shared=sorted(a.keys() & b.keys())
        state=("pair-disagrees" if any(a[k]!=b[k] for k in shared) else
               "both-complete" if len(shared)==3 else
               "landmark-only-complete" if len(a)==3 else
               "marker-only-complete" if len(b)==3 else "no-complete-route")
        verdict.append((case,*masks,len(shared),state,0))
    for name,h,r in (
        ("points",("segment","route","tick","candidate","evidence","adopted"),raw),
        ("segments",("segment","landmark_mask","marker_mask","paired","state","effects"),verdict),
    ):
        with (d/(name+".csv")).open("x",newline="") as f:
            w=csv.writer(f,lineterminator="\n");w.writerow(h);w.writerows(r)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    if a.new_dir: export(a.new_dir)
    print("BF043: ten synthetic segments, two routes; no detector or real media.")
