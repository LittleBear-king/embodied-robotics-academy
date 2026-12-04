import json
from pathlib import Path
import sys


# Independent coloring on eight columns. Stacked colored strips per unique object;
# duplicate the blue strip only in the per-owner comparison.
def card(reason, u, o, p, s, q, area, where, budget):
    return dict(reason=reason, unique_by_cell=u, owner_sum_by_cell=o,
                unique_peak=p, sampled_peak=s, owner_sum_peak=q,
                unique_area=area, peak_cells=where, budget=budget)


expected = {"window":[0,8],"samples":[0,2,4,6],"limit":9,"cases":{
    "short_shared": card(None,[4,4,7,14,7,7,4,4],[4,4,10,17,10,10,4,4],14,7,17,51,[3],"miss"),
    "same_tick_replace": card(None,[5]*8,[5]*8,5,5,5,40,list(range(8)),"pass"),
    "outside_end": card(None,[0,4,4,4,4,4,4,0],[0,4,4,4,4,4,4,0],4,4,4,24,[1,2,3,4,5,6],"pass"),
    "carries": card(None,[4,4,7,3,3,3,3,3],[4,4,7,3,3,3,3,3],7,7,7,30,[2],"pass"),
    "reset_scope_unknown": card("reset_scope_unknown",None,None,None,None,None,None,None,"unknown"),
    "missing_middle": card("missing_middle",None,None,None,None,None,None,None,"unknown"),
}}
actual = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
    raise SystemExit("independent paper columns differ")
print("independent paper columns agree")
