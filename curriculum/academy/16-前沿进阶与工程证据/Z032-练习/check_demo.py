"""Independent static moments/load balances for the fixed teaching cards."""
import json
import sys
from pathlib import Path

def yes(g,loads,cap="unlimited_paper_model"):
    return dict(reason="eligible",geometry=g,loads=loads.split(),capacity=cap)
def no(r,g=None):
    return dict(reason=r,geometry=g,loads=None,capacity=None)
rows=dict(inside=yes("interior","5 3 4"),edge=yes("boundary","0 6 6"),vertex=yes("boundary","12 0 0"),
          outside=no("eligible","outside"),a_inactive=no("eligible","outside"),
          segment=yes("lower_dimension","6 6"),one=yes("lower_dimension","12"),
          off_one=no("eligible","outside"),capped=yes("interior","5 3 4","exceeded"),
          wrong_time=no("contact_time_unqualified"),tilted=no("common_plane_unqualified"),
          external=no("gravity_only_unqualified"),dynamic=no("static_contract_unqualified"))
w=dict(tangential_demand="7",triangle_total_bound="6",
       square_loads_a="3 3 3 3".split(),square_loads_b="6 0 6 0".split())
if json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))!=dict(rows=rows,extra_witness=w):
    raise SystemExit("Z032 independent gravitation/moment/cone witness mismatch")
print("Z032 hand check: thirteen geometry/eligibility cards, two nonunique loads and friction bound")
