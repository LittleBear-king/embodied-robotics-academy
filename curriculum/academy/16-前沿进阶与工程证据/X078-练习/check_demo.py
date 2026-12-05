"""Independent pencil calculations, hand-fixed; no import from lab."""
import json
from pathlib import Path
import sys

def need(t, msg):
    if not t:
        raise SystemExit(msg)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need((r["scope"],r["rule"])==("synthetic_ruler_cards","closed_band_2_dwell_3_cut_6"),"scope")
cards=r["cards"]
short=("fail","2","2",None)
gap=("unknown","1","3",None)
table={"A_good":("pass","3","3","4"),"B_good":("pass","3","3","4"),
       "A_short":short,"B_short_dense":short,
       "A_gap":gap,"B_gap":gap,"touching_band":("unknown","0","3",None),
       "deadline_equal":("pass","3","3","6"),
       "after_deadline":short}
reject={"missing_mapping":{"status":"unknown","reason":"missing_mapping"},
        "other_rule":{"status":"incomparable","reason":"criterion_mismatch"},
        "overlapping":{"status":"invalid","reason":"overlap_or_wrong_origin"}}
need(set(cards)==set(table)|set(reject),"cards")
for name,w in table.items():
    c=cards[name]
    need(tuple(c[key] for key in ("status","lower_run","upper_run","earliest_proven_completion"))==w,name)
for name,w in reject.items():
    need(cards[name]==w,name)
good=[["0","1","outside",["3","4"]],["1","4","inside",["-2","2"]],["4","6","outside",["4","4"]]]
gap_blocks=[["0","1","outside",["3","3"]],["1","2","inside",["0","0"]],
            ["2","3","gap",None],["3","4","inside",["2","2"]],["4","6","outside",["4","4"]]]
need(cards["A_good"]["blocks"]==cards["B_good"]["blocks"]==good,"unit/range/tick normalization")
need(cards["A_gap"]["blocks"]==cards["B_gap"]["blocks"]==gap_blocks,"gap handling")
need(cards["B_short_dense"]["blocks"][:3]==[
    ["0","1/2","inside",["0","0"]],["1/2","1","inside",["0","0"]],
    ["1","2","inside",["0","0"]]],"densification")
need(cards["touching_band"]["blocks"][0]==["0","3","ambiguous",["2","3"]],"boundary ambiguity")
need(cards["deadline_equal"]["blocks"][-1]==["3","6","inside",["2","2"]],"clip")
print("independent pencil plate: 12 cases; signed/tick invariance, dwell, partial evidence")
