"""Exact pencil table derived separately, no import from the enumerator."""
import json
from pathlib import Path
import sys

def need(test, why):
    if not test:
        raise SystemExit(why)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need((r["policy"],r["scope"])==("physical_instance_holdout","synthetic_only"),"scope")
p=[["t","e"]]
data={
    "alias_same":("forced_overlap",1,1,0,p,p,{"t":"A","e":"A"},None),
    "reused_mark":("proved_disjoint",1,0,1,[],[],None,{"t":"A","e":"B"}),
    "mixed_worlds":("mixed",2,1,1,p,[],{"t":"A","e":"A"},{"t":"A","e":"C"}),
    "unresolved_but_disjoint":("proved_disjoint",2,0,2,[],[],None,{"t":"A","e":"B"}),
    "separation_witness":("proved_disjoint",1,0,1,[],[],None,{"t":"A","e":"B","n":"A"}),
    "forced_without_fixed_pair":("forced_overlap",2,2,0,[["t1","e"],["t2","e"]],[],
                                  {"t1":"A","t2":"B","e":"A"},None),
    "same_object_bridge":("forced_overlap",1,1,0,p,p,{"t":"A","e":"A","n":"A"},None),
    "incompatible_evidence":("inconsistent",0,0,0,[],None,None,None),
}
special={
    "open_catalog":{"status":"unresolved_manifest","missing_domains":["e"]},
    "duplicate_event_id":{"status":"invalid_manifest","reason":"duplicate_event_id"},
}
need(set(r["cards"])==set(data)|set(special),"card keys")
keys=("status","worlds","overlap_worlds","disjoint_worlds","possible_pairs",
      "unavoidable_pairs","example_overlap","example_disjoint")
for c,target in data.items():
    need(tuple(r["cards"][c][k] for k in keys)==target,c)
for c,target in special.items():
    need(r["cards"][c]==target,c)
print("pencil table verified: three forced, three disjoint, one mixed, one inconsistent, one open and one invalid")
