"""Fixed pencil results, independent of inference and probe selection."""
from pathlib import Path
import json
import sys

def need(ok,why):
    if not ok:
        raise SystemExit(why)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need((r["scope"],r["model_boundary"])==("paper_display_only","one_fixed_rule_of_four_no_real_diagnosis"),"scope")
whole=["gain_two","held_two","offset_one","stale_one"]
pair=["offset_one","stale_one"]
t={
    "one_mark":("multiple_in_finite_family",whole,["compared"]),
    "longer_ramp":("multiple_in_finite_family",pair,["compared"]*3),
    "flat_selected_stale":("one_in_finite_family",["stale_one"],["compared"]*3),
    "flat_selected_offset":("one_in_finite_family",["offset_one"],["compared"]*3),
    "wide_step":("multiple_in_finite_family",["held_two","stale_one"],["compared"]*2),
    "unjoined_flat":("multiple_in_finite_family",pair,["compared","compared","unjoined_identity"]),
    "contradiction":("none_in_finite_family",[],["compared"]*2),
    "step_selected_gain":("one_in_finite_family",["gain_two"],["compared"]*2),
    "missing_response":("multiple_in_finite_family",pair,["compared","compared","missing_result"]),
}
need(set(r["cards"])==set(t),"case set")
for k,expect in t.items():
    c=r["cards"][k]
    need((c["status"],c["survivors"],[d["state"] for d in c["steps"]])==expect,k)
need(r["cards"]["one_mark"]["steps"][0]["predictions"]==dict.fromkeys(whole,2),"one mark")
need(r["cards"]["longer_ramp"]["steps"][2]["predictions"]==
     {"gain_two":6,"held_two":2,"offset_one":4,"stale_one":4},"ramp identity")
need(r["cards"]["wide_step"]["steps"][1]["predictions"]==
     {"gain_two":0,"held_two":2,"offset_one":1,"stale_one":3},"step")
plans={
    "all_budget_two":[("ramp_other",1,2),("flat_two",2,2),("repeat",1,4)],
    "all_budget_four":[("step_zero",4,1),("ramp_other",1,2),("flat_two",2,2),("repeat",1,4)],
    "ramp_budget_four":[("flat_two",2,1),("step_zero",4,1),("ramp_other",1,2),("repeat",1,2)],
}
for k,v in plans.items():
    got=r["paper_probe_order"][k]
    need([(d["probe"],d["cost"],d["worst_remaining"]) for d in got]==v,k)
need(r["paper_probe_order"]["ramp_budget_four"][0]["partitions"]==
     {"3":["offset_one"],"2":["stale_one"]},"flat split")
print("paper oracle: nine reports, exact predictions, and three probe policies")
