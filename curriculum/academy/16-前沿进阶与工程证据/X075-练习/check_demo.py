"""Fixed expected arithmetic from the independent pencil worksheet."""
import json
from pathlib import Path
import sys

def need(cond,why):
    if not cond:
        raise SystemExit(why)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need(r["scope"]=="synthetic_cards_no_participants","scope")
test={
    "A":([100,77,45,34,30,17],"17/30","7/10","250/11",["17/100","87/100"],"observed"),
    "B":([100,77,39,33,30,18],"3/5","14/25","500/17",["9/50","22/25"],"observed"),
    "sparse":([100,77,40,32,30,24],"4/5","127/145","29/5",["6/25","47/50"],"singleton"),
    "never_covered":([100,50,25,22,20,16],"4/5",None,None,["4/25","24/25"],"absent_frame"),
    "scoring_gap":([100,77,30,27,20,16],"4/5",None,None,["4/25","24/25"],"no_score"),
    "census":([100,100,100,100,100,70],"7/10","7/10","100",["7/10","7/10"],"observed"),
}
need(set(r["cards"])==set(test)|{"invalid"},"card names")
for h, row in test.items():
    c=r["cards"][h]
    got=(c["counts"],c["crude_observed"],c["standardized_if_exchangeable"],c["weight_only_ess"],
         c["bounds"]["target"],c["strata"]["challenging"]["support"])
    need(got==row,h)
need(r["cards"]["invalid"]=={"status":"invalid","reason":"population_chain:challenging"},"invalid")
need(r["cards"]["A"]["bounds"]=={"target":["17/100","87/100"],"frame":["17/77","64/77"],
           "invited":["17/45","32/45"],"enrolled":["1/2","21/34"]},"A stages")
need(r["cards"]["B"]["bounds"]=={"target":["9/50","22/25"],"frame":["18/77","65/77"],
           "invited":["6/13","9/13"],"enrolled":["6/11","7/11"]},"B stages")
need(r["comparison"]=={"crude_A_minus_B":"-1/30","standardized_A_minus_B":"7/50",
                       "target_difference_bounds_no_joint_constraints":["-71/100","69/100"]},"ranking")
need(r["design_demo"]=={"draw_probabilities":["3/4","1/4"],"target_mean":"1/2",
                       "ht_estimates":["0","2"],"mean_ht":"1/2","mean_unweighted":"1/4"},"design")
print("independent pencil audit: seven cards, four denominator windows, reversed ranking and two-draw design")
