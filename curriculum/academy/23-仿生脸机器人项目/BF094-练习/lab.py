"""Paper power-slot model only. No audio files, devices or perception data."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

W = 8
SLOW = dict(distance="paper-seat-A", pose="same-facing-v1", move="same-shape-v1",
            onset=1, end=7, background=[2]*W, combined=[2,4,4,4,4,4,4,2])
FAST = dict(distance="paper-seat-A", pose="same-facing-v1", move="same-shape-v1",
            onset=1, end=4, background=[2]*W, combined=[2,5,9,6,2,2,2,2])


def compare(a,b):
    for k in ("distance","pose","move"):
        if a[k]!=b[k]:
            return {"state":"UNMATCHED_CONTEXT","axis":k}
    rows=[]
    for z in (a,b):
        bg=z["background"]
        mix=z["combined"]
        i,j=z["onset"],z["end"]
        if (bg is None or len(bg)!=W or len(mix)!=W or
            not all(type(v) is int and v>=0 for v in bg+mix) or not 0<=i<j<=W):
            return {"state":"UNKNOWN_WINDOW"}
        if bg != a["background"]:
            return {"state":"UNMATCHED_BACKGROUND"}
        d=[m-p for m,p in zip(mix,bg)]
        if min(d)<0 or any(d[:i]+d[j:]):
            return {"state":"UNSUPPORTED_RESIDUAL"}
        total=sum(d)
        rows.append(dict(active=j-i, peak=max(d), total=total,
                         whole_mean=str(Fraction(total,W)),
                         active_mean=str(Fraction(total,j-i)),
                         cue_error=abs(4-j)))
    s,f=rows
    choices={}
    for key, caps in {"quiet":(4,4), "on_cue":(8,1),"tight":(4,1)}.items():
        choices[key]=[k for k,x in zip(("slow","fast"),rows)
                      if x["peak"]<=caps[0] and x["cue_error"]<=caps[1]]
    return dict(state="PAPER_COMPARABLE", slow=s,fast=f, eligible=choices)


def report():
    results = {
        "matched":compare(SLOW,FAST),
        "wrong_distance":compare(SLOW,dict(FAST,distance="paper-seat-B")),
        "wrong_facing":compare(SLOW,dict(FAST,pose="other-facing")),
        "wrong_action":compare(SLOW,dict(FAST,move="other-shape")),
        "missing_floor":compare(SLOW,dict(FAST,background=None)),
        "drifting_floor":compare(SLOW,dict(FAST,background=[3]*W)),
        "wrong_window":compare(SLOW,dict(FAST,combined=FAST["combined"][:4])),
        "negative_residual":compare(SLOW,dict(FAST,combined=[1]+FAST["combined"][1:])),
        "outside_window_event":compare(SLOW,dict(FAST,combined=FAST["combined"][:-1]+[3])),
        "quiet_tie":compare(SLOW,dict(FAST,combined=[2,6,5,4,2,2,2,2])),
    }
    return dict(contract="BF094-paper-v1", slot_count=W, quiet=[4,4], on_cue=[8,1],
                tight=[4,1], slow_input=SLOW, fast_input=FAST, results=results)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--new-dir",type=Path)
    a=p.parse_args()
    payload=json.dumps(report(),sort_keys=True,indent=2)+"\n"
    if a.new_dir is None:
        print(payload,end="")
    else:
        a.new_dir.mkdir()
        (a.new_dir/"report.json").write_text(payload,encoding="utf-8")
