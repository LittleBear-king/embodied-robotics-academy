"""Pure offline equivalence of paper rulers under one fixed acceptance rule."""
from argparse import ArgumentParser
from fractions import Fraction as F
import json
from pathlib import Path

HORIZON,DWELL=6,3
LOW,HIGH=-2,2
RULE="closed_band_2_dwell_3_cut_6"
MAPPING={"A":(0,F(1),100,F(1)),
         "B":(50,F(1,2),2000,F(-1,10)),
         "unknown":None}
A_GOOD=((0,1,103,104),(1,4,98,102),(4,6,104,104))
B_GOOD=((50,52,1960,1970),(52,58,1980,2020),(58,62,1960,1960))
CARDS={
    "A_good":("A",RULE,A_GOOD),
    "B_good":("B",RULE,B_GOOD),
    "A_short":("A",RULE,((0,2,100,100),(2,3,103,103),(3,5,100,100),(5,6,104,104))),
    "B_short_dense":("B",RULE,((50,51,2000,2000),(51,52,2000,2000),(52,54,2000,2000),
                               (54,56,1970,1970),(56,59,2000,2000),(59,60,2000,2000),
                               (60,62,1960,1960))),
    "A_gap":("A",RULE,((0,1,103,103),(1,2,100,100),(3,4,102,102),(4,6,104,104))),
    "B_gap":("B",RULE,((50,52,1970,1970),(52,54,2000,2000),(56,58,1980,1980),(58,62,1960,1960))),
    "touching_band":("A",RULE,((0,3,102,103),(3,6,104,104))),
    "deadline_equal":("A",RULE,((0,3,103,103),(3,7,102,102))),
    "after_deadline":("A",RULE,((0,4,103,103),(4,8,102,102))),
    "missing_mapping":("unknown",RULE,A_GOOD),
    "other_rule":("A","dwell_2",A_GOOD),
    "overlapping":("A",RULE,((0,4,102,102),(3,6,100,100))),
}

def normalize(spec, raw):
    t0,dt,z0,gain=spec
    lo_time=F(0)
    found=[]
    for a,b,l,u in raw:
        if a>=b or l>u:
            raise ValueError("invalid_interval")
        start,end=(a-t0)*dt,(b-t0)*dt
        if start<lo_time:
            raise ValueError("overlap_or_wrong_origin")
        lo_time=end
        a,b=sorted(((l-z0)*gain,(u-z0)*gain))
        flag=("inside" if LOW<=a and b<=HIGH else
              "outside" if b<LOW or HIGH<a else "ambiguous")
        if start>=HORIZON:
            continue
        end=min(end,HORIZON)
        found.append((start,end,flag,(a,b)))
    return found

def project(found):
    cursor=F(0)
    values=[]
    for start,end,kind,v in found:
        if start>cursor:
            values.append((cursor,start,"gap",None))
        values.append((start,end,kind,v))
        cursor=end
    if cursor<HORIZON:
        values.append((cursor,F(HORIZON),"gap",None))
    return values

def summarize(card):
    device,rule,rows=card
    if rule!=RULE:
        return {"status":"incomparable","reason":"criterion_mismatch"}
    spec=MAPPING[device]
    if spec is None:
        return {"status":"unknown","reason":"missing_mapping"}
    try:
        blocks=project(normalize(spec,rows))
    except ValueError as exc:
        return {"status":"invalid","reason":str(exc)}
    streak_low=streak_high=best_low=best_high=F(0)
    earliest=None
    for a,b,k,_ in blocks:
        length=b-a
        old=streak_low
        streak_low=streak_low+length if k=="inside" else F(0)
        streak_high=streak_high+length if k!="outside" else F(0)
        best_low=max(best_low,streak_low)
        best_high=max(best_high,streak_high)
        if earliest is None and streak_low>=DWELL:
            earliest=a+DWELL-old
    status="pass" if best_low>=DWELL else "fail" if best_high<DWELL else "unknown"
    return {"status":status,"lower_run":str(best_low),"upper_run":str(best_high),
            "earliest_proven_completion":None if earliest is None else str(earliest),
            "blocks":[[str(a),str(b),k,None if v is None else list(map(str,v))] for a,b,k,v in blocks]}

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("--new-dir",type=Path,required=True)
    opts=p.parse_args()
    report={"scope":"synthetic_ruler_cards","rule":RULE,"cards":{k:summarize(c) for k,c in CARDS.items()}}
    opts.new_dir.mkdir()
    (opts.new_dir/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")

if __name__=="__main__":
    main()
