"""Frozen synthetic inputs reused by a rule and a toy lookup policy."""
import argparse
import csv
from pathlib import Path

FRAMES=((0,0,0),(1,1,0),(2,2,1),(3,3,0),(4,2,1),(5,1,0),(6,0,1),(7,2,0))
LOOKUP=(0,2,1,3)
MODES=("rule_only","lookup_only","hot","wrong_schema","wrong_domain","stale_output","unready","missing_reply")
SCHEMA="mouth-intent-v1"
DOMAIN="paper-slot-v1"

def proposal(mode,t,level,close,epoch):
    rule=epoch==1
    if mode=="missing_reply" and epoch==2 and t==5:
        return None
    schema="mouth-intent-v0" if mode=="wrong_schema" and epoch==2 else SCHEMA
    domain="alternate" if mode=="wrong_domain" and epoch==2 else DOMAIN
    nonce=1 if mode=="stale_output" and epoch==2 and t==5 else epoch
    value=0 if close else level if rule else LOOKUP[level]
    return schema,domain,nonce,t,value

def gate(p,epoch,t,close):
    if p is None:
        return "missing",None
    schema,domain,seen_epoch,seen_t,value=p
    if (schema,domain)!=(SCHEMA,DOMAIN):
        return "contract_mismatch",None
    if (seen_epoch,seen_t)!=(epoch,t):
        return "stale_identity",None
    if type(value) is not int or not 0<=value<=3 or (close and value!=0):
        return "value_rejected",None
    return "accepted",value

def play(mode):
    out=[]
    epoch=2 if mode=="lookup_only" else 1
    for t,level,close in FRAMES:
        switch=""
        if t==4 and mode not in ("rule_only","lookup_only"):
            if mode in ("wrong_schema","wrong_domain","unready"):
                switch="stayed_rule"
                attempt=proposal(mode,t,level,close,2)
                reason="not_ready" if mode=="unready" else gate(attempt,2,t,close)[0]
                switch+=":"+reason
            else:
                epoch=2
                switch="committed"
        p=proposal(mode,t,level,close,epoch)
        status,value=gate(p,epoch,t,close)
        out.append((mode,t,level,close,epoch,switch,p[2] if p else None,status,value))
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-dir",type=Path)
    out=parser.parse_args().new_dir
    rows=[r for mode in MODES for r in play(mode)]
    expected={
     "rule_only":[0,1,0,3,0,1,0,2],"lookup_only":[0,2,0,3,0,2,0,1],
     "hot":[0,1,0,3,0,2,0,1],
     "stale_output":[0,1,0,3,0,None,0,1],
     "missing_reply":[0,1,0,3,0,None,0,1],
    }
    for mode in MODES:
        if [r[-1] for r in rows if r[0]==mode]!=expected.get(mode,expected["rule_only"]):
            raise RuntimeError(mode)
    bad=[
     ("wrong_version",("v0",DOMAIN,2,4,0),4,1,"contract_mismatch"),
     ("wrong_tick",(SCHEMA,DOMAIN,2,3,0),4,1,"stale_identity"),
     ("closure_breach",(SCHEMA,DOMAIN,2,4,1),4,1,"value_rejected"),
     ("dtype_breach",(SCHEMA,DOMAIN,2,5,True),5,0,"value_rejected"),
     ("range_breach",(SCHEMA,DOMAIN,2,5,4),5,0,"value_rejected"),
    ]
    probes=[]
    for label,p,t,close,exp in bad:
        status,v=gate(p,2,t,close)
        if (status,v)!=(exp,None):
            raise RuntimeError(label)
        probes.append((label,*p,t,close,status,v))
    if out:
        out.mkdir()
        for name,head,data in (
           ("frozen.csv","tick,level,close",FRAMES),
           ("runs.csv","mode,tick,level,close,active_epoch,switch,reply_epoch,status,output",rows),
           ("probes.csv","name,schema,domain,reply_epoch,reply_tick,value,target_tick,close,status,output",probes),
        ):
            with (out/name).open("x",encoding="utf-8",newline="") as f:
                w=csv.writer(f,lineterminator="\n"); w.writerow(head.split(",")); w.writerows(data)
    print(f"{len(MODES)} synthetic runs; {len(rows)} replay rows; {len(probes)} isolated interface probes")
if __name__=="__main__":
    main()
