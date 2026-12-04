"""Paper-only left/right assembly and harness inspection."""
import argparse,csv
from pathlib import Path
# slot, role label, key, near harness tag, distal tag, independent paper trace.
GOOD=(("L","L","notch-L","H-L","H-L","to-L"),("R","R","notch-R","H-R","H-R","to-R"))
def change(index,column,value):
    result=[list(x) for x in GOOD]
    result[index][column]=value
    return tuple(tuple(x) for x in result)
CASES=(
 ("baseline",GOOD,"ready_for_review"),
 ("reversed_parts",(("L","R","notch-R","H-L","H-L","to-L"),("R","L","notch-L","H-R","H-R","to-R")),"key_mismatch"),
 ("wrong_keys_correct_labels",change(0,2,"notch-R"),"key_mismatch"),
 ("labels_swapped",change(0,1,"R"),"part_mark_mismatch"),
 ("wrong_near",change(0,3,"H-R"),"harness_mark_mismatch"),
 ("wrong_distal",change(1,4,"H-L"),"harness_mark_mismatch"),
 ("hidden_cross_right",change(1,5,"to-L"),"route_mismatch"),
 ("hidden_cross_left",change(0,5,"to-R"),"route_mismatch"),
 ("unknown_route",change(0,5,""),"route_unknown"),
 ("unknown_mark",change(0,4,""),"harness_mark_unknown"),
 ("unknown_key",change(1,2,""),"key_unknown"),
 ("missing_part",(GOOD[1],),"slots_incomplete"),
 ("duplicate_slot",(GOOD[0],GOOD[0]),"slots_incomplete"),
)
def inspect(rows,frame):
    if frame!="robot-front-reference-A":
        return "reference_unknown",""
    if sorted(r[0] for r in rows)!=["L","R"]:
        return "slots_incomplete",""
    ordered=sorted(rows)
    for column,stem,kind in ((2,"notch-","key"),(1,"","part_mark"),
                             (3,"H-","harness_mark"),(4,"H-","harness_mark"),
                             (5,"to-","route")):
        for r in ordered:
            if not r[column]:
                return kind+"_unknown",r[0]
            if r[column]!=stem+r[0]:
                return kind+"_mismatch",r[0]
    return "ready_for_review",""
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
    records,summaries=[],[]
    for case,rows,exp in (*CASES,("unknown_frame",GOOD,"reference_unknown")):
        frame="" if case=="unknown_frame" else "robot-front-reference-A"
        status,slot=inspect(rows,frame)
        if status!=exp or inspect(tuple(reversed(rows)),frame)!=(status,slot): raise RuntimeError(case)
        blind=sorted((r[0],r[1]) for r in rows)==[("L","L"),("R","R")]
        records.extend((case,frame,*r) for r in rows)
        summaries.append((case,status,slot,"yes" if blind else "no"))
    if out:
        out.mkdir()
        for file,header,data in (
            ("inputs.csv","case,frame,slot,part_label,key,near_label,distal_label,paper_trace",records),
            ("decisions.csv","case,result,first_slot,blind_part_labels_pass",summaries)):
            with (out/file).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(header.split(",")); w.writerows(data)
    print(f"{len(summaries)} synthetic cases; {len(records)} paper records; {sum(r[1]=='ready_for_review' for r in summaries)} reviewable")
if __name__=="__main__": main()
