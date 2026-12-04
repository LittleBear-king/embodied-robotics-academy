"""Paper service sequence only; no equipment, files as inputs, or drivers."""
import argparse,csv
from pathlib import Path

ORDER=("freeze","snapshot","support","open_cover","detach_tag","remove_link",
       "install_link","reconnect_tag","close_cover","repeat_static","compare_adjacent")
REFERENCE={"link_identity":"link-L-v1","orientation":"index-L","harness":"stub-L",
           "center":10,"edge":18,"adjacent":30}
GOOD=("link-L-v1","index-L","stub-L",10,18,30)
DATA=(
 ("normal",ORDER,GOOD,"review_only"),
 ("no_freeze",ORDER[1:],GOOD,"wrong_step"),
 ("remove_before_support",ORDER[:2]+("remove_link",)+ORDER[2:],GOOD,"wrong_step"),
 ("missing_snapshot",ORDER[:1]+ORDER[2:],GOOD,"wrong_step"),
 ("wrong_link",ORDER,("link-R-v1",*GOOD[1:]),"identity_changed"),
 ("mirrored",ORDER,(*GOOD[:1],"index-R",*GOOD[2:]),"orientation_changed"),
 ("misroute",ORDER,(*GOOD[:2],"stub-R",*GOOD[3:]),"harness_changed"),
 ("same_center_bad_edge",ORDER,(*GOOD[:4],21,30),"edge_changed"),
 ("neighbor_changed",ORDER,(*GOOD[:5],33),"adjacent_changed"),
 ("measurement_gap",ORDER,(*GOOD[:4],None,30),"measurement_unknown"),
 ("skip_adjacent",ORDER[:-1],GOOD,"incomplete"),
 ("duplicate_retest",ORDER+("repeat_static",),GOOD,"extra_step"),
)
def check(steps,values):
    for i,step in enumerate(steps):
        if i>=len(ORDER): return "extra_step",i
        if step!=ORDER[i]: return "wrong_step",i
    if len(steps)<len(ORDER): return "incomplete",len(steps)
    for i,(name,old,new) in enumerate(zip(REFERENCE,REFERENCE.values(),values)):
        if new is None: return "measurement_unknown",i
        if i<3 and new!=old:
            return ("identity_changed","orientation_changed","harness_changed")[i],i
        if i>=3 and abs(new-old)>1:
            return name+"_changed",i
    return "review_only",None

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--new-dir",type=Path); out=p.parse_args().new_dir
    events,observations,results=[],[],[]
    for name,steps,values,exp in DATA:
        status,at=check(steps,values)
        if status!=exp: raise RuntimeError(name)
        events.extend((name,i,s) for i,s in enumerate(steps))
        observations.extend((name,k,ref,value) for (k,ref),value in zip(REFERENCE.items(),values))
        results.append((name,status,at,"yes" if values[3]==10 else "no"))
    if out:
        out.mkdir()
        for name,header,rows in (
            ("steps.csv","case,index,step",events),
            ("observations.csv","case,field,reference,after",observations),
            ("results.csv","case,status,offending_index,blind_center_pass",results)):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(header.split(",")); w.writerows(rows)
    print(f"{len(DATA)} cases; {len(events)} virtual steps; {len(observations)} supplied observations")
if __name__=="__main__": main()
