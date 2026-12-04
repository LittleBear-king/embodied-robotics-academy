"""Synthetic severity/detectability review, no real experiments or risk estimates."""
import argparse,csv
from pathlib import Path
# S: ordinal impact; D: larger means poorer detection; V: detection evidence.
DATA=(
 ("lost_limit",4,1,"known","retain_independent_gate"),
 ("silent_motion",4,3,"known","block_and_rework"),
 ("minor_ambiguous",2,2,"known","feature_detection"),
 ("decorative_late",1,4,"known","feature_detection"),
 ("mark_missing",2,None,"missing","obtain_detection_evidence"),
 ("uncertain_effect",None,1,"known","obtain_impact_evidence"),
 ("bad_detection_hint",4,1,"stale","block_pending_evidence"),
 ("late_alarm",4,1,"after_effect","block_pending_evidence"),
 ("ordinary_ready",2,1,"known","track"),
 ("mid_low_visibility",3,3,"known","block_and_rework"),
 ("mid_good",3,1,"known","review_control"),
 ("minor_incomplete",1,1,"missing","obtain_detection_evidence"),
)
def policy(s,d,v):
    if s is None: return "obtain_impact_evidence"
    if d is None or v!="known":
        return "block_pending_evidence" if s>=3 else "obtain_detection_evidence"
    if s==4: return "retain_independent_gate" if d==1 else "block_and_rework"
    if s==3: return "review_control" if d<=2 else "block_and_rework"
    return "track" if d==1 else "feature_detection"
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
    rows=[]
    for name,s,d,v,expected in DATA:
        m=policy(s,d,v)
        if m!=expected: raise RuntimeError(name)
        rows.append((name,s,d,v,s*d if s and d else None,m))
    perturb=[]
    for s in range(1,5):
        for d in range(1,5):
            perturb.append((s,d,s*d,policy(s,d,"known"),policy(s,d,"stale")))
    if out:
        out.mkdir()
        for name,h,data in (
          ("cases.csv","case,severity,detectability,source,blind_product,measure",rows),
          ("matrix.csv","severity,detectability,blind_product,known_measure,stale_measure",perturb)):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(h.split(",")); w.writerows(data)
    print(f"{len(rows)} synthetic modes; {len(perturb)} ordinal cells; no observed probabilities")
if __name__=="__main__": main()
