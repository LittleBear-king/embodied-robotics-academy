"""Fixed paper roles and binomial-table predictions; no import from lab."""
import json
from pathlib import Path
import sys

def need(p,m):
    if not p:
        raise SystemExit(m)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need(r["scope"]=="synthetic_only","scope")
exp={
    "clean":("pass_on_manifest",["A","B"],[],[]),
    "selection_fit":("rejected",["A","B"],["forbidden_read:normalizer:B"],[]),
    "test_fit_indirect":("rejected",["A","B","C"],["forbidden_read:normalizer:C","score_already_consumed:C"],[]),
    "test_selected":("rejected",["A","B","C"],["forbidden_read:winner:C","score_already_consumed:C"],[]),
    "score_same_selection":("rejected",["A","B"],["not_final_score:B","score_already_consumed:B"],[]),
    "score_trained_on":("rejected",["A","B"],["not_final_score:A","score_already_consumed:A"],[]),
    "unknown_dependency":("unknown",["A","B"],[],["artifact:manual_note"]),
    "failure_with_unknown":("rejected",["A","B","C"],["forbidden_read:winner:C","score_already_consumed:C"],["artifact:manual_note"]),
    "orphan_historical_artifact":("pass_on_manifest",["A","B"],[],[]),
    "selection_as_fit_input":("rejected",["A","B"],["role_backflow:preselection_fit:winner"],[]),
    "unknown_group":("unknown",["A","B","D"],[],["group:D"]),
}
need(set(r["cards"])==set(exp),"card set")
for k,v in exp.items():
    item=r["cards"][k]
    expected_artifacts = (["candidates","normalizer","preselection_fit","winner"]
                          if k=="selection_as_fit_input" else ["candidates","normalizer","winner"])
    need(item["used_artifacts"]==expected_artifacts,k+" footprint")
    need(tuple(item[j] for j in ("status","development_reads","violations","gaps"))==v,k)
exact={
    "independent_candidates":(16,[1,8,7],"11/16","1/2","3/16"),
    "identical_candidates":(4,[1,2,1],"1/2","1/2","0"),
    "complementary_candidates":(4,[0,2,2],"3/4","1/2","1/4"),
}
need(set(r["exact"])==set(exact),"selection modes")
for k,v in exact.items():
    need(tuple(r["exact"][k][j] for j in ("selection_worlds","winning_correct_histogram",
         "selection_rate","fresh_rate","selection_minus_fresh"))==v,k)
print("paper role and binomial tables verified: eleven audits and three exact worlds")
