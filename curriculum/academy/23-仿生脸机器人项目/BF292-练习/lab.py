"""Synthetic signed closure/release offsets, never records or plays media."""
import argparse,csv
from pathlib import Path
# name, edge, enqueue, actual fake anchor, fake mouth, observation clock, observed edge, evidence
CASES=(
 ("late_close","close",80,100,110,"ref","close","present"),
 ("early_close","close",80,100,94,"ref","close","present"),
 ("late_release","release",90,125,131,"ref","release","present"),
 ("early_release","release",90,125,120,"ref","release","present"),
 ("zero_release","release",90,125,125,"ref","release","present"),
 ("enqueue_only","close",80,None,110,"ref","close","enqueue"),
 ("wrong_clock","close",80,100,110,"another","close","present"),
 ("wrong_edge","release",90,125,131,"ref","close","present"),
 ("missing_mouth","release",90,125,None,"ref","release","present"),
 ("A2","close",60060,60100,60110,"ref","close","present"),
 ("A3","close",120040,120100,120110,"ref","close","present"),
 ("B2","close",60080,60100,60130,"ref","close","present"),
 ("B3","close",120080,120100,120150,"ref","close","present"),
 ("uncertain_anchor","release",90,125,131,"ref","release","estimate"),
)
def evaluate(row):
    _,want,enq,actual,mouth,clock,edge,evidence=row
    if evidence!="present" or actual is None:
        return "anchor_unverified",None
    if clock!="ref":
        return "clock_mismatch",None
    if want!=edge:
        return "edge_mismatch",None
    if mouth is None:
        return "mouth_missing",None
    return "resolved",mouth-actual
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
 res=[]
 for row in CASES:
    status,value=evaluate(row)
    enq,mouth=row[2],row[4]
    res.append((row[0],row[1],status,value,mouth-enq if mouth is not None and row[5]=="ref" and row[1]==row[6] else None))
 if [r[3] for r in res]!=[10,-6,6,-5,0,None,None,None,None,10,10,30,50,None]:
    raise RuntimeError(res)
 if out:
    out.mkdir()
    for name,h,data in (
      ("events.csv","case,expected_edge,enqueue,audio_anchor,mouth,obs_clock,observed_edge,quality",CASES),
      ("offsets.csv","case,edge,status,mouth_minus_presentation,mouth_minus_enqueue_debug",res),
    ):
      with (out/name).open("x",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(data)
 print(f"{len(res)} synthetic edge cases; {sum(r[2]=='resolved' for r in res)} resolved")
if __name__=="__main__": main()
