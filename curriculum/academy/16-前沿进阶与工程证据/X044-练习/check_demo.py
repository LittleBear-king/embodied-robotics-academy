import json
import sys
from pathlib import Path

def r(actual,n,rate,label="valid"):
    return dict(actual=actual,seen_count=n,reason=label,rate=rate)

core={"AL":r("AL",6,"3/4"),"AR":r("AR",2,"1/4"),"BL":r("BL",4,"1/2")}
base=dict(rows=core|{"BR":r("BR",6,"3/4")},observed_rate="9/16",
          plan_band=["9/16","9/16"],qualified=4)

def partial(br):
    return dict(rows=core|{"BR":br},observed_rate="1/2",
                plan_band=["3/8","5/8"],qualified=3)

want=dict(cases=dict(
    full=base,missing_br=partial(r(None,None,None,"missing")),
    wrong_position=partial(r("BL",6,None,"wrong_position")),
    wrong_category=partial(r("AR",6,None,"wrong_category"))),
    contrasts=dict(position_A="-1/2",position_B="1/4",category_L="-1/4",category_R="1/2",
                   interaction="3/4",history_like="3/4",crossed="3/8",
                   mean_A="1/2",mean_B="5/8",mean_L="5/8",mean_R="1/2"))
if json.loads(Path(sys.argv[1]).read_bytes())!=want:
    raise SystemExit("hand-derived cell/eligibility/aggregate evidence mismatch")
print("four dossiers, exact 2x2 contrasts, and three separate absent/ineligible reasons verified")
