"""J095 offline differential review and replay, never repair or hardware access."""
from pathlib import Path
import json


def diagnosis(r):
    if r["scope"]!="paper_rev2" or r["symptom"]!="纸面输出方向或响应异常":
        raise ValueError("wrong paper scope")
    if type(r["command_positive"]) is not bool or type(r["independent_geometry"]) is not bool:
        raise ValueError("invalid booleans")
    own,external,age,sign=(r[k] for k in ("local_position_delta","reference_position_delta",
                                        "feedback_age_ms","stored_sign"))
    if any(x is not None and type(x) is not int for x in (own,external,age,sign)):
        raise ValueError("invalid paper signal")
    if age is not None and age<0 or sign not in (None,-1,1):
        raise ValueError("invalid paper time or sign")
    candidates=[]
    if not r["command_positive"] or not r["independent_geometry"] or None in (own,external,age,sign):
        state="insufficient_evidence"
    else:
        if external<0 and sign==-1:
            candidates.append("signed_mapping_candidate")
        if own==0 and external!=0 and age>20:
            candidates.append("stale_feedback_candidate")
        if len(candidates)>1:
            state="multiple_candidates"
        elif candidates:
            state="paper_candidate_only"
        elif external>0 and own>0 and abs(own-external)<=2 and 0<=age<=20 and sign==1:
            state="paper_reference_matches"
        else:
            state="unresolved_without_supported_candidate"
    return {"state":state,"candidates":candidates,"actual_cause_proved":False}


def evidence(record):
    before,after=map(diagnosis,(record["before"],record["after"]))
    present=(before["state"]=="paper_candidate_only" and after["state"]=="paper_reference_matches"
             and record["untouched_control_pass"] is True)
    return {"paper_replay_reconciled":present,"before":before,"after":after,
            "actual_repair_done":False,"use_release":False}


if __name__=="__main__":
    d=json.loads(Path(__file__).with_name("records.json").read_text())
    for k,v in d.items():
        print(k,{x:evidence(y) for x,y in v.items()} if k=="replay_records" else diagnosis(v))
