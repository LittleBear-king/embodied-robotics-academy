"""Paper checks only. No device API, action sink, or energization path."""
import argparse,csv
from pathlib import Path
from dataclasses import dataclass,replace
@dataclass(frozen=True)
class Input:
    isolation:str="paper_isolated"
    profile:str="asset-A"
    version:str="cal-2"
    integrity:str="verified"
    declared:str="signed_contract"
    neutral:tuple=(0,0)
    observed:tuple=(0,0)
    obs_epoch:int=2
    epoch:int=2
    request:str="none"
BASE=Input()
CASES=(
 ("good",BASE,"review_only"),
 ("good_manual",replace(BASE,request="manual"),"review_only"),
 ("isolation_missing",replace(BASE,isolation="unknown"),"isolation_unverified"),
 ("asset_mismatch",replace(BASE,profile="asset-B"),"asset_mismatch"),
 ("version_mismatch",replace(BASE,version="cal-1"),"version_mismatch"),
 ("integrity_failure",replace(BASE,integrity="invalid"),"integrity_unverified"),
 ("unsigned_neutral",replace(BASE,declared="unknown"),"neutral_unverified"),
 ("neutral_missing",replace(BASE,neutral=(0,None)),"neutral_unverified"),
 ("neutral_wrong",replace(BASE,neutral=(0,1)),"neutral_mismatch"),
 ("observation_missing",replace(BASE,observed=(0,None)),"observation_unverified"),
 ("observation_disagrees",replace(BASE,observed=(1,0)),"observation_mismatch"),
 ("observation_old",replace(BASE,obs_epoch=1),"observation_unverified"),
 ("manual_wrong_version",replace(BASE,version="cal-1",request="manual"),"version_mismatch"),
 ("automatic_attempt",replace(BASE,request="automatic"),"request_blocked"),
)
def check(f):
    if f.isolation!="paper_isolated": return "isolation_unverified"
    if f.profile!="asset-A": return "asset_mismatch"
    if f.version!="cal-2": return "version_mismatch"
    if f.integrity!="verified": return "integrity_unverified"
    if f.declared!="signed_contract" or None in f.neutral: return "neutral_unverified"
    if f.neutral!=(0,0): return "neutral_mismatch"
    if f.obs_epoch!=f.epoch or None in f.observed: return "observation_unverified"
    if f.observed!=f.neutral: return "observation_mismatch"
    if f.request=="automatic": return "request_blocked"
    return "review_only"
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
    rows,inputs=[],[]
    for key,f,expect in CASES:
        status=check(f)
        if status!=expect: raise RuntimeError(key)
        rows.append((key,status,"no","yes" if f.neutral[0]==0 else "no"))
        inputs.append((key,f.isolation,f.profile,f.version,f.integrity,f.declared,
                       *f.neutral,*f.observed,f.obs_epoch,f.epoch,f.request))
    if out:
        out.mkdir()
        for name,head,data in (
          ("inputs.csv","case,isolation,profile,version,integrity,declared,neutral_left,neutral_right,observed_left,observed_right,obs_epoch,epoch,request",inputs),
          ("results.csv","case,status,paper_action_emitted,blind_first_axis_pass",rows)):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(head.split(",")); w.writerows(data)
    print(f"{len(rows)} paper cases; 2 review-only; 0 action paths")
if __name__=="__main__": main()
