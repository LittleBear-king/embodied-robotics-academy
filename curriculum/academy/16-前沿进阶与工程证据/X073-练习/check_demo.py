"""A fixed independent cell diagram cross-check, no import from lab."""
import json
from pathlib import Path
import sys

def need(c,m):
    if not c:
        raise SystemExit(m)

r=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
need((r["scope"],r["unit"])==("synthetic_only","source_cell"),"scope")
S,T,Q="S/0","S/1","Q/0"
def f(raw,unique,unknown,by):
    return {"raw_slots":raw,"known_unique":unique,"unresolved_slots":unknown,"by_root":by}
p={
    "overlap":("same_source",f(6,6,0,{S:[[0,6]]}),f(6,6,0,{S:[[4,10]]}),[S],{S:[[4,6]]},2,2),
    "adjacent":("same_source",f(4,4,0,{S:[[0,4]]}),f(4,4,0,{S:[[4,8]]}),[S],{},0,0),
    "nested":("same_source",f(3,3,0,{S:[[3,6]]}),f(3,3,0,{S:[[5,8]]}),[S],{S:[[5,6]]},1,1),
    "repeated_slots":("disjoint_sources",f(6,3,0,{S:[[0,3]]}),f(3,3,0,{Q:[[0,3]]}),[],{},0,0),
    "multi_parent":("same_source",f(3,3,0,{Q:[[2,4]],S:[[2,3]]}),f(6,6,0,{Q:[[3,6]],T:[[0,3]]}),[Q],{Q:[[3,4]]},1,1),
    "epoch_reset":("disjoint_sources",f(5,5,0,{S:[[2,7]]}),f(5,5,0,{T:[[2,7]]}),[],{},0,0),
    "known_overlap_and_gap":("same_source",f(6,4,2,{S:[[0,4]]}),f(3,3,0,{S:[[3,6]]}),[S],{S:[[3,4]]},1,None),
    "source_gap_only":("unknown_source",f(2,0,2,{}),f(2,2,0,{Q:[[2,4]]}),[],{},0,None),
}
want=("status","train","test","shared_roots","overlap_by_root","known_overlap","overlap_exact")
need(set(r["cards"])==set(p)|{"out_of_bounds"},"card scope")
for k,v in p.items():
    need(tuple(r["cards"][k][key] for key in want)==v,k)
need(r["cards"]["out_of_bounds"]=={"status":"invalid_manifest","reason":"out_of_bounds"},"invalid")
print("pencil cell diagrams verified: 9 cards, 5 shared, 2 disjoint, 1 unknown, 1 invalid")
