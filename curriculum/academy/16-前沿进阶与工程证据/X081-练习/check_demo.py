"""Fixed pencil-grid predictions with no dependency on forward/inverse enumeration."""
import json
from pathlib import Path
import sys

def need(ok,msg):
    if not ok:
        raise SystemExit(msg)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need(r["scope"]=="fictional_positive_proportion_tables"
     and r["assumption"]=="same_method_each_card_independent_latent_rows_known_precision","scope")
all8=["macro_observed:even","macro_observed:up","macro_planned:even","macro_planned:up",
      "micro_observed:even","micro_observed:up","micro_planned:even","micro_planned:up"]
e=["micro_observed:even"]
o=["micro_observed:even","micro_observed:up"]
p=["micro_planned:even","micro_planned:up"]
many,one,none="multiple_candidates","one_candidate_within_family","no_method_within_family"
table={
    "symmetric_only":(many,all8,all8),
    "discriminating_probe":(one,e,e),
    "coarse_precision":(many,o,o),
    "unknown_subcount":(one,e,[]),
    "different_reports_same_method_assumed":(none,[],[]),
    "empty_observed_group":(many,o,o),
    "planned_denominator_probe":(many,p,p),
    "outside_hypothesis_family":(none,[],[]),
}
need(set(r["cards"])==set(table),"cards")
for name,t in table.items():
    c=r["cards"][name]
    need(tuple(c[k] for k in ("status","possible_methods","robust_over_all_latent_counts"))==t,name)
probe=r["cards"]["discriminating_probe"]["observations"]["probe"]["methods"]
expected=["0.75","0.75","0.44","0.44","0.62","0.63","0.42","0.42"]
for key,shown in zip(all8,expected):
    need(probe[key]["possible_displays"]==[shown],key)
cens=r["cards"]["unknown_subcount"]["observations"]["censored"]
need(cens["world_count"]==3 and cens["methods"][e[0]]==
     {"possible_displays":["0.38","0.50","0.62"],"undefined_worlds":0,"matching_counts":[[2,3]]},"latent witness")
z=r["cards"]["empty_observed_group"]["observations"]["zero"]["methods"]
need(z["macro_observed:even"]=={"possible_displays":[],"undefined_worlds":1,"matching_counts":[]},"zero")
need(r["rounding_order"]=={"late_round":"0.2","early_then_average_then_round":"0.3",
                           "per_group_early":["0.3","0.2"]},"rounding order")
print("independent pencil grid: eight inverse cards, rounding order and zero denominator")
