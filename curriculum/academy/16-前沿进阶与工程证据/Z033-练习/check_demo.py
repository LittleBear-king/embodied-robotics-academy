"""Independent boundary interpolation and paper polynomial answer."""
import json
import sys
from pathlib import Path

def yes(r,ends,t=None,v=None,p=None):
    return dict(reason=r,endpoints=ends,hit=t,post_speed=v,split_endpoint=p)
rows=dict(wall=yes("eligible",["2","-1"],"2/3","3/2","1/2"),
          right_edge=yes("eligible",["2","0"],"1","1","0"),
          separating=yes("not_approaching",["0","2"]),
          empty=yes("no_hit_this_step",["2","1"]),
          overlap=yes("initial_overlap",["-1","1"]),
          wrong_pair=yes("unbound_geometry",None),unspecified_path=yes("path_unqualified",None))
both=["1/3","2/3"]
a=dict(rows=rows,slab=dict(forward=both,reverse=both,miss=None),
       polynomial=dict(shallow=dict(endpoint_gap=["3/16","3/16"],zero_times=["1/4","3/4"],role="hidden_overlap"),
                       tangent=dict(endpoint_gap=["1/4","1/4"],zero_times=["1/2"],role="touch_without_crossing")),
       order=dict(disjoint="a_first",touch="unresolved",overlap="unresolved"))
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=a:
    raise SystemExit("Z033 independent contact-boundary witness mismatch")
print("Z033 hand-check: bracket/reset, thin slab, hidden crossing/touch, interval event order")
