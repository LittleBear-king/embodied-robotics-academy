import json
import sys
from pathlib import Path

def r(e,a,s,v=None):
    return dict(event=e,available=a,state=s,scored=v)

core={
 "A":r(2,3,"usable",1),"B":r(3,6,"usable",0),"C":r(4,7,"late"),
 "D":r(5,5,"usable",1),"E":r(6,6,"outside_event_window"),
 "F":r(None,4,"unknown_event"),"G":r(1,2,"outside_event_window"),
 "H":r(4,None,"unknown_availability"),
}
delayed={
 "A":r(2,4,"usable",1),"B":r(3,7,"late"),"C":r(4,8,"late"),
 "D":r(5,6,"usable",1),"E":r(6,7,"outside_event_window"),
 "F":r(None,5,"unknown_event"),"G":r(1,3,"outside_event_window"),
 "H":r(4,None,"unknown_availability"),
}
ref=dict(rows=core,ids=list("ABD"),passed=2,conditional="2/3",plan_band=["2/5","4/5"])
late=dict(rows=delayed,ids=list("AD"),passed=2,conditional="1",plan_band=["2/5","1"])
retro=dict(rows=core|{"C":r(4,7,"usable",1)},ids=list("ABCD"),passed=3,
           conditional="3/4",plan_band=["3/5","4/5"])
want=dict(reference=ref,delayed=late,reordered=ref,retrospective=retro,
          bad_proxy=dict(ids=list("ADFG"),conditional="3/4"))
if json.loads(Path(sys.argv[1]).read_bytes())!=want:
    raise SystemExit("independent two-clock/window/cutoff evidence mismatch")
print("four eight-card views and counterexample; IDs, fixed plan bounds and information boundary checked")
