"""Fixed fraction and applicability table from independent paper work."""
import json
from pathlib import Path
import sys

def need(test,why):
    if not test:
        raise SystemExit(why)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need((r["scope"],r["assumption"])==("fictional_paper_benchmark",
     "conditional_bounds_assume_stable_slice_rates_for_supported_mass"),"scope")
c=r["cards"]
base=("13/20","13/20",["51/65","4/5"],[["51/100","43/50"],["13/25","87/100"]],["-9/25","17/50"])
thin=("2/5","2/5",["9/10","4/5"],[["9/25","24/25"],["8/25","23/25"]],["-14/25","16/25"])
table={"benchmark_as_published":base,"unknown_clock":thin,"compatible_slice_without_rate":("13/20",*thin[1:]),
       "complete_paper_bridge":("1","1",["141/200","149/200"],[["141/200","141/200"],["149/200","149/200"]],["-1/25","-1/25"]),
       "renamed_narrow_target":("1","1",["3/4","4/5"],[["3/4","3/4"],["4/5","4/5"]],["-1/20","-1/20"]),
       "mismatch_and_gap":base}
need(set(c)==set(table)|{"duplicate_slice"},"case scope")
fields=("descriptor_compatible_mass","numeric_support_mass","covered_target_conditional",
        "target_conditional_bounds","difference_conditional_bounds")
for k,v in table.items():
    need(tuple(c[k][j] for j in fields)==v,k)
    need(c[k]["without_transport_assumption"]==[["0","1"],["0","1"]],k+" assumption")
main=c["benchmark_as_published"]
need(main["source_mixed_observed_rows_only"]==["21/25","33/50"],"raw leaderboard")
need([main["slices"][k]["status"] for k in ("ordinary","stress","deadline","assistance","novel")]
     ==["supported_on_paper","supported_on_paper","mismatch","mismatch","out_of_support"],"scope causes")
need(c["unknown_clock"]["slices"]["stress"]["missing"]==["clock"] and
     c["unknown_clock"]["slices"]["stress"]["status"]=="unverified","unclear metadata")
need(c["compatible_slice_without_rate"]["slices"]["stress"]["status"]=="no_slice_rate","absent stratum result")
need(c["mismatch_and_gap"]["slices"]["deadline"]==
     {"status":"mismatch","weight":"3/20","missing":["clock"],"different":["event"]},"dual diagnosis")
need(c["renamed_narrow_target"]["excluded_source_only_labels"]==["assistance","deadline"],"different target")
need(c["duplicate_slice"]=={"status":"invalid_manifest","reason":"duplicate_slice"},"duplicate")
print("independent paper audit: seven scope cards, conditional bounds, and no-assumption guard")
