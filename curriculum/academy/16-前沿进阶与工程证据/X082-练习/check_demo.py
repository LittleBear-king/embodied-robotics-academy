"""Pencil-picture oracle: independent from the two algorithmic implementations."""
import json
from pathlib import Path
import sys

def need(c,m):
    if not c:
        raise SystemExit(m)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need((r["scope"],r["horizon"])==("fictional_half_open_cells",8),"scope")
good={
    "overlap":(6,4,3,7,1,12,3,[[3,6]],[[3,4]]),
    "touch_only":(4,4,0,8,0,8,1,[],[[0,8]]),
    "stitch":(8,4,4,8,0,12,2,[[2,6]],[[2,6]]),
    "nested":(6,1,1,6,2,10,3,[[3,4]],[[3,4]]),
    "all_empty":(0,0,0,0,8,0,0,[],[[0,8]]),
    "distinct_ids_same_bounds":(3,3,3,3,5,9,3,[[2,5]],[[2,5]]),
}
bad={"duplicate_identity":"duplicate_identity","out_of_window":"out_of_window","unknown_lane":"unknown_lane"}
need(set(r["cases"])==set(good)|set(bad),"fixture identities")
keys=("left_union","right_union","intersection","union","blank","record_cells","peak_records",
      "intersection_ranges","peak_ranges")
for k,v in good.items():
    q=r["cases"][k]
    need(q["status"]=="ok" and tuple(q[c] for c in keys)==v,k)
for k,v in bad.items():
    need(r["cases"][k]=={"status":"rejected","reason":v},k)
print("9 paper cases verified: 6 valid and 3 invalid")
