"""Manual form and arithmetic, independent of the generator."""
from fractions import Fraction
import json
import sys
from pathlib import Path

STATES={"wrong_distance":("UNMATCHED_CONTEXT","distance"),
        "wrong_facing":("UNMATCHED_CONTEXT","pose"),
        "wrong_action":("UNMATCHED_CONTEXT","move"),
        "missing_floor":("UNKNOWN_WINDOW",None),
        "drifting_floor":("UNMATCHED_BACKGROUND",None),
        "wrong_window":("UNKNOWN_WINDOW",None),
        "negative_residual":("UNSUPPORTED_RESIDUAL",None),
        "outside_window_event":("UNSUPPORTED_RESIDUAL",None)}
KEYS="active peak total whole_mean active_mean cue_error".split()


def verify(r):
    if r["contract"]!="BF094-paper-v1" or r["slot_count"]!=8:
        raise ValueError("wrong fixture")
    cards=r["results"]
    if set(cards)!=set(STATES)|{"matched","quiet_tie"}:
        raise ValueError("case inventory")
    for key,(state,axis) in STATES.items():
        expected={"state":state}
        if axis:
            expected["axis"]=axis
        if cards[key]!=expected:
            raise ValueError("qualified inputs: "+key)
    exp = {"slow":(6,2,12,"3/2","2",3),"fast":(3,7,14,"7/4","14/3",0)}
    m=cards["matched"]
    if m["state"]!="PAPER_COMPARABLE" or m["eligible"]!={"quiet":["slow"],"on_cue":["fast"],"tight":[]}:
        raise ValueError("scene screen")
    for name,val in exp.items():
        x=m[name]
        raw=r[name+"_input"]
        if tuple(x[k] for k in KEYS)!=val:
            raise ValueError("arithmetic")
        if sum(raw["combined"])-sum(raw["background"])!=x["total"] or \
                Fraction(x["whole_mean"])*8!=Fraction(x["active_mean"])*x["active"]:
            raise ValueError("ledger conservation")
    t=cards["quiet_tie"]
    if t["state"]!="PAPER_COMPARABLE" or t["eligible"]!={"quiet":["slow","fast"],"on_cue":["fast"],"tight":["fast"]}:
        raise ValueError("inclusive scene bound")
    if tuple(t["fast"][k] for k in KEYS)!=(3,4,9,"9/8","3",0):
        raise ValueError("handcrafted tie")
    print("BF094 PASS: 10 paper cards, fixed distance and floor, three editorial proxies")


if __name__=="__main__":
    p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/"demo/report.json"
    verify(json.loads(p.read_text(encoding="utf-8")))
