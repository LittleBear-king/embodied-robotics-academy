"""Hand-made decision table and independent bounded arithmetic checks."""
import json
from pathlib import Path
import sys

EL="ELIGIBLE"
BP="BLOCKED_PEAK"
UK="EVIDENCE_UNKNOWN"

def c(state,left,right,l,r,expected):
    return dict(state=state,judgments={left:l,right:r},defended=expected)

def mechanical(state,l,r,*keep):
    return c(state,"linkage","gear",l,r,list(keep))

def model(state,l,r,*keep):
    return c(state,"static","history",l,r,list(keep))

D="PAPER_DEFENDABLE"
U="UNRESOLVED"
E = {
    "mechanical_nominal":mechanical(D,EL,EL,"linkage"),
    "mechanical_tight":mechanical(D,BP,EL,"gear"),
    "mechanical_infeasible":mechanical("NO_FEASIBLE",BP,BP),
    "mechanical_mixed_scope":mechanical(U,EL,UK),
    "mechanical_missing":mechanical(U,EL,UK),
    "mechanical_tie":mechanical(D,EL,EL,"gear","linkage"),
    "model_nominal":model(D,EL,BP,"static"),
    "model_history_improved":model(D,EL,EL,"history"),
    "model_holdout_leak":model(U,EL,UK),
    "metric_even":dict(state="COMPLETE",legacy_observed_mean="1",peak=1,eligible=True),
    "metric_spike":dict(state="COMPLETE",legacy_observed_mean="1",peak=4,eligible=False),
    "metric_missing":dict(state="INCOMPLETE",legacy_observed_mean="0",peak=None,eligible=False),
    "metric_empty":dict(state="INVALID_RECORD"),
}

def verify(p):
    r=json.loads(p.read_text(encoding="utf-8"))
    if r["contract"]!="BF100-paper-v1" or r["hardware"]!="NOT_RUN" or r["cases"]!=E:
        raise ValueError("manual case table")
    recs=((1,1,1,1),(0,0,0,4))
    if len({sum(x)/4 for x in recs})!=1 or [all(i<=2 for i in x) for x in recs]!=[True,False]:
        raise ValueError("metric contrast")
    for limit in range(0,12):
        a=[(value,label) for value,label,peak in ((4,"linkage",2),(8,"gear",1)) if limit>=peak]
        expected=None if limit==0 else "gear" if limit==1 else "linkage"
        if (min(a)[1] if a else None)!=expected:
            raise ValueError("threshold contrast")
    print("BF100 PASS: 13 synthetic cases; 12 hand mechanical thresholds; hardware NOT_RUN")

if __name__=="__main__":
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json")
